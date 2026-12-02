import asyncpg
import json
from typing import Annotated

from fastapi import (
    APIRouter,
    HTTPException,
    Query,
    status,
    Depends,
    BackgroundTasks,
)

from app.database import get_pool
from app.schemas import EmployeeCreate, EmployeeResponse, EmployeeUpdate
from app.utils.background_tasks import log_employee_creation
from app.auth.dependencies import get_current_user

PoolDependency = Annotated[
    asyncpg.Pool,
    Depends(get_pool),
]


router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
    dependencies=[Depends(get_current_user)],
)


# CREATE EMPLOYEE
@router.post(
    "",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_employee(
    employee: EmployeeCreate,
    pool: PoolDependency,
    background_tasks: BackgroundTasks,
):
    try:
        async with pool.acquire() as connection:
            async with connection.transaction():

                # 1. Check whether the email already exists.
                existing_employee = await connection.fetchrow(
                    """
                    SELECT id
                    FROM employees
                    WHERE email = $1
                    """,
                    str(employee.email),
                )

                if existing_employee:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="An employee with this email already exists.",
                    )

                # 2. Insert the employee.
                row = await connection.fetchrow(
                    """
                    INSERT INTO employees (
                        name, email, date_of_birth, phone, address
                    )
                    VALUES ($1, $2, $3, $4, $5)
                    RETURNING
                        id, name, email, date_of_birth, phone, address
                    """,
                    employee.name,
                    str(employee.email),
                    employee.date_of_birth,
                    employee.phone,
                    employee.address,
                )

                # 3. Insert the employee's positions.
                positions = []

                for position in employee.positions:
                    position_row = await connection.fetchrow(
                        """
                        INSERT INTO positions (
                            name, description, effective_date, employee_id
                        )
                        VALUES ($1, $2, $3, $4)
                        RETURNING
                            id, name, description,
                            effective_date, employee_id
                        """,
                        position.name,
                        position.description,
                        position.effective_date,
                        row["id"],
                    )

                    positions.append(dict(position_row))

                # 4. Prepare the response.
                result = dict(row)
                result["positions"] = positions

                # 5. Schedule a background task.
                background_tasks.add_task(
                    log_employee_creation,
                    result["id"],
                    result["name"],
                )

                return result

    except asyncpg.UniqueViolationError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An employee with this email already exists.",
        )


# GET ALL EMPLOYEES
# GET ALL EMPLOYEES WITH SERVER-SIDE PAGINATION
@router.get("")
async def list_employees(
    pool: PoolDependency,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=100),
    search: str | None = Query(default=None, min_length=1),
):
    offset = (page - 1) * limit

    async with pool.acquire() as connection:
        # 1. Count all employees matching the search.
        total_count = await connection.fetchval(
            """
            SELECT COUNT(*)
            FROM employees e
            WHERE (
                $1::text IS NULL
                OR e.name ILIKE '%' || $1 || '%'
                OR e.email ILIKE '%' || $1 || '%'
                OR e.phone ILIKE '%' || $1 || '%'
            )
            """,
            search,
        )

        # 2. Fetch only the employees for the requested page.
        rows = await connection.fetch(
            """
            SELECT
                e.id,
                e.name,
                e.email,
                e.date_of_birth,
                e.phone,
                e.address,
                COALESCE(
                    jsonb_agg(
                        jsonb_build_object(
                            'id', p.id,
                            'name', p.name,
                            'description', p.description,
                            'effective_date', p.effective_date,
                            'employee_id', p.employee_id
                        )
                        ORDER BY p.id ASC
                    ) FILTER (WHERE p.id IS NOT NULL),
                    '[]'::jsonb
                ) AS positions
            FROM employees e
            LEFT JOIN positions p ON p.employee_id = e.id
            WHERE (
                $1::text IS NULL
                OR e.name ILIKE '%' || $1 || '%'
                OR e.email ILIKE '%' || $1 || '%'
                OR e.phone ILIKE '%' || $1 || '%'
            )
            GROUP BY e.id
            ORDER BY e.id ASC
            LIMIT $2 OFFSET $3
            """,
            search,
            limit,
            offset,
        )

    items = []

    for row in rows:
        employee = dict(row)

        if isinstance(employee["positions"], str):
            employee["positions"] = json.loads(
                employee["positions"]
            )

        items.append(employee)

    return {
        "items": items,
        "total_count": total_count,
        "page": page,
        "limit": limit,
    }

# GET ONE EMPLOYEE
@router.get(
    "/{employee_id}",
    response_model=EmployeeResponse,
)
async def get_employee(
    employee_id: int,
    pool: PoolDependency,
):
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            """
            SELECT
                e.id,
                e.name,
                e.email,
                e.date_of_birth,
                e.phone,
                e.address,
                COALESCE(
                    jsonb_agg(
                        jsonb_build_object(
                            'id', p.id,
                            'name', p.name,
                            'description', p.description,
                            'effective_date', p.effective_date,
                            'employee_id', p.employee_id
                        )
                        ORDER BY p.id ASC
                    ) FILTER (WHERE p.id IS NOT NULL),
                    '[]'::jsonb
                ) AS positions
            FROM employees e
            LEFT JOIN positions p ON p.employee_id = e.id
            WHERE e.id = $1
            GROUP BY e.id
            """,
            employee_id,
        )

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found.",
        )

    employee = dict(row)

    if isinstance(employee["positions"], str):
        employee["positions"] = json.loads(
            employee["positions"]
        )

    return employee


# UPDATE EMPLOYEE AND POSITIONS
@router.put(
    "/{employee_id}",
    response_model=EmployeeResponse,
)
async def update_employee(
    employee_id: int,
    employee: EmployeeUpdate,
    pool: PoolDependency,
):
    # Collect only Employee fields provided by the client.
    update_data = employee.model_dump(
        exclude_unset=True,
        exclude={"positions", "delete_position_ids"},
    )

    # Check whether the request includes position updates.
    positions_provided = "positions" in employee.model_fields_set
    positions = employee.positions or []
    delete_position_ids = employee.delete_position_ids

    if (
        not update_data
        and not positions_provided
        and not delete_position_ids
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "At least one field or position operation "
                "must be provided."
            ),
        )

    # Only these Employee columns can be updated.
    allowed_fields = {
        "name",
        "email",
        "date_of_birth",
        "phone",
        "address",
    }

    fields = [
        field
        for field in update_data
        if field in allowed_fields
    ]

    set_clause = ", ".join(
        f"{field} = ${index}"
        for index, field in enumerate(fields, start=1)
    )

    values = [
        str(update_data[field])
        if field == "email"
        else update_data[field]
        for field in fields
    ]

    try:
        async with pool.acquire() as connection:
            async with connection.transaction():

                # 1. Check email only when the client changes it.
                # Exclude the current employee from the search.
                if "email" in update_data:
                    existing_employee = await connection.fetchrow(
                        """
                        SELECT id
                        FROM employees
                        WHERE email = $1
                          AND id != $2
                        """,
                        str(update_data["email"]),
                        employee_id,
                    )

                    if existing_employee:
                        raise HTTPException(
                            status_code=status.HTTP_409_CONFLICT,
                            detail=(
                                "An employee with this email "
                                "already exists."
                            ),
                        )

                # 2. Update Employee fields only when provided.
                if fields:
                    query = f"""
                        UPDATE employees
                        SET {set_clause}
                        WHERE id = ${len(values) + 1}
                        RETURNING
                            id, name, email,
                            date_of_birth, phone, address
                    """

                    row = await connection.fetchrow(
                        query,
                        *values,
                        employee_id,
                    )

                else:
                    row = await connection.fetchrow(
                        """
                        SELECT
                            id, name, email,
                            date_of_birth, phone, address
                        FROM employees
                        WHERE id = $1
                        FOR UPDATE
                        """,
                        employee_id,
                    )

                if row is None:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail="Employee not found.",
                    )

                # 3. Create new positions or update existing ones.
                for position in positions:

                    # Create a new position when ID is not provided.
                    if position.id is None:
                        if (
                            position.name is None
                            or position.description is None
                            or position.effective_date is None
                        ):
                            raise HTTPException(
                                status_code=(
                                    status.HTTP_422_UNPROCESSABLE_ENTITY
                                ),
                                detail=(
                                    "New positions require name, "
                                    "description, and effective_date."
                                ),
                            )

                        await connection.execute(
                            """
                            INSERT INTO positions (
                                name, description,
                                effective_date, employee_id
                            )
                            VALUES ($1, $2, $3, $4)
                            """,
                            position.name,
                            position.description,
                            position.effective_date,
                            employee_id,
                        )

                    else:
                        # Find the existing position belonging
                        # to this employee.
                        existing = await connection.fetchrow(
                            """
                            SELECT
                                id, name, description, effective_date
                            FROM positions
                            WHERE id = $1
                              AND employee_id = $2
                            FOR UPDATE
                            """,
                            position.id,
                            employee_id,
                        )

                        if existing is None:
                            raise HTTPException(
                                status_code=status.HTTP_404_NOT_FOUND,
                                detail=(
                                    f"Position {position.id} not found "
                                    f"for employee {employee_id}."
                                ),
                            )

                        # Preserve fields omitted from the request.
                        new_name = (
                            position.name
                            if "name" in position.model_fields_set
                            else existing["name"]
                        )

                        new_description = (
                            position.description
                            if "description"
                            in position.model_fields_set
                            else existing["description"]
                        )

                        new_effective_date = (
                            position.effective_date
                            if "effective_date"
                            in position.model_fields_set
                            else existing["effective_date"]
                        )

                        # The database does not allow NULL descriptions.
                        if new_description is None:
                            raise HTTPException(
                                status_code=(
                                    status.HTTP_422_UNPROCESSABLE_ENTITY
                                ),
                                detail=(
                                    "Position description cannot be null."
                                ),
                            )

                        await connection.execute(
                            """
                            UPDATE positions
                            SET name = $1,
                                description = $2,
                                effective_date = $3
                            WHERE id = $4
                              AND employee_id = $5
                            """,
                            new_name,
                            new_description,
                            new_effective_date,
                            position.id,
                            employee_id,
                        )

                # 4. Delete selected positions belonging to this employee.
                for position_id in delete_position_ids:
                    delete_result = await connection.execute(
                        """
                        DELETE FROM positions
                        WHERE id = $1
                          AND employee_id = $2
                        """,
                        position_id,
                        employee_id,
                    )

                    if delete_result == "DELETE 0":
                        raise HTTPException(
                            status_code=status.HTTP_404_NOT_FOUND,
                            detail=(
                                f"Position {position_id} not found "
                                f"for employee {employee_id}."
                            ),
                        )

                # 5. Fetch the final position list.
                position_rows = await connection.fetch(
                    """
                    SELECT
                        id, name, description,
                        effective_date, employee_id
                    FROM positions
                    WHERE employee_id = $1
                    ORDER BY id
                    """,
                    employee_id,
                )

                result = dict(row)
                result["positions"] = [
                    dict(position)
                    for position in position_rows
                ]

                return result

    except asyncpg.UniqueViolationError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An employee with this email already exists.",
        )


# DELETE EMPLOYEE
@router.delete(
    "/{employee_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_employee(
    employee_id: int,
    pool: PoolDependency,
):
    async with pool.acquire() as connection:
        async with connection.transaction():
            result = await connection.execute(
                """
                DELETE FROM employees
                WHERE id = $1
                """,
                employee_id,
            )

            if result == "DELETE 0":
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Employee not found.",
                )

    return None