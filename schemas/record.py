from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime


class RecordCreate(BaseModel):
    amount: float
    type: str       # "income" or "expense"
    category: str
    date: datetime
    notes: Optional[str] = None

    @field_validator("type")
    @classmethod
    def type_must_be_valid(cls, v):
        if v not in ("income", "expense"):
            raise ValueError("type must be 'income' or 'expense'")
        return v

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v):
        if v <= 0:
            raise ValueError("amount must be greater than zero")
        return v

    @field_validator("category")
    @classmethod
    def category_not_empty(cls, v):
        if not v.strip():
            raise ValueError("category cannot be blank")
        return v.strip()


class RecordUpdate(BaseModel):
    amount: Optional[float] = None
    type: Optional[str] = None
    category: Optional[str] = None
    date: Optional[datetime] = None
    notes: Optional[str] = None


class RecordOut(BaseModel):
    id: int
    amount: float
    type: str
    category: str
    date: datetime
    notes: Optional[str]
    created_by: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PaginatedRecords(BaseModel):
    total: int
    skip: int
    limit: int
    records: list[RecordOut]
