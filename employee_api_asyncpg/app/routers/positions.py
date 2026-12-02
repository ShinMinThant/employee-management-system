
from typing import Annotated

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_pool
from app.schemas import PositionResponse
from app.auth.dependencies import get_current_user

PoolDependency = Annotated[
    asyncpg.Pool,
    Depends(get_pool),
]

router = APIRouter(
    prefix="/positions",
    tags=["Positions"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/", response_model=dict)

async def get_positions(
    pool: PoolDependency,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=15, ge=1, le=100),
):
    offset = (page - 1) * limit

    async with pool.acquire() as connection:
        total = await connection.fetchval(
            "SELECT COUNT(*) FROM positions"
        )

        rows = await connection.fetch(
            """
            SELECT
                p.id,
                p.name,
                p.description,
                p.effective_date,
                p.employee_id,
                e.name AS employee_name
            FROM positions AS p
            JOIN employees AS e ON e.id = p.employee_id
            ORDER BY p.id
            LIMIT $1 OFFSET $2
            """,
            limit,
            offset,
        )

    return {
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit,
        "positions": [dict(row) for row in rows],
    }


@router.get("/count")
async def count_positions(
    pool: PoolDependency,
):
    async with pool.acquire() as connection:
        total = await connection.fetchval(
            "SELECT COUNT(*) FROM positions"
        )

    return {"total_positions": total}


@router.get("/{position_id}")
async def get_position(
    position_id: int,
    pool: PoolDependency,
):
    async with pool.acquire() as connection:
        row = await connection.fetchrow(
            """
            SELECT
                p.id,
                p.name,
                p.description,
                p.effective_date,
                p.employee_id,
                e.name AS employee_name
            FROM positions AS p
            JOIN employees AS e ON e.id = p.employee_id
            WHERE p.id = $1
            """,
            position_id,
        )

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Position not found.",
        )

    return dict(row)
