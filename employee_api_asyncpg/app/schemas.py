
import re
from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class PositionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None
    effective_date: date

    @field_validator("effective_date")
    @classmethod
    def validate_effective_date(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("Effective date cannot be in the future.")
        return value

class PositionUpdateItem(BaseModel):
    # Existing position ID; required when updating an existing position.
    id: int | None = Field(default=None, gt=0)

    # Only update fields provided in the request body.
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    effective_date: date | None = None

    @field_validator("effective_date")
    @classmethod
    def validate_effective_date(
        cls, value: date | None
    ) -> date | None:
        if value is not None and value > date.today():
            raise ValueError("Effective date cannot be in the future.")
        return value


class EmployeeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    date_of_birth: date | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=20)
    address: str | None = Field(default=None, min_length=1)

    positions: list[PositionUpdateItem] | None = None
    delete_position_ids: list[int] = Field(default_factory=list)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return value

        normalized = re.sub(r"[\s-]", "", value)

        if not re.fullmatch(r"(09\d{7,9}|\+959\d{7,9})", normalized):
            raise ValueError(
                "Phone must be a valid Myanmar number, "
                "such as 0912345678 or +95912345678"
            )

        return normalized

class EmployeeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    date_of_birth: date
    phone: str = Field(min_length=7, max_length=20)
    address: str = Field(min_length=1)
    positions: list[PositionCreate] = Field(default_factory=list)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        normalized = re.sub(r"[\s-]", "", value)

        if not re.fullmatch(r"(09\d{7,9}|\+959\d{7,9})", normalized):
            raise ValueError(
                "Phone must be a valid Myanmar number, "
                "such as 0912345678 or +95912345678"
            )

        return normalized

class PositionResponse(BaseModel):
    id: int
    name: str
    description: str | None
    effective_date: date
    employee_id: int

    model_config = ConfigDict(from_attributes=True)


class EmployeeResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    date_of_birth: date
    phone: str
    address: str
    positions: list[PositionResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)
