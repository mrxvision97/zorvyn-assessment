from sqlalchemy.orm import Session
from fastapi import HTTPException
from datetime import datetime, timezone
from typing import Optional
from models.record import FinancialRecord
from schemas.record import RecordCreate, RecordUpdate


def get_records(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    type: Optional[str] = None,
    category: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    search: Optional[str] = None,
) -> dict:
    """List active records with optional filters and search. Returns total count for pagination."""
    q = db.query(FinancialRecord).filter(FinancialRecord.deleted_at == None)

    if type:
        q = q.filter(FinancialRecord.type == type)
    if category:
        q = q.filter(FinancialRecord.category == category)
    if date_from:
        q = q.filter(FinancialRecord.date >= date_from)
    if date_to:
        q = q.filter(FinancialRecord.date <= date_to)
    if search:
        # search across category and notes — useful when you remember a keyword but not the exact category
        term = f"%{search}%"
        q = q.filter(
            FinancialRecord.category.ilike(term) | FinancialRecord.notes.ilike(term)
        )

    total = q.count()
    records = q.order_by(FinancialRecord.date.desc()).offset(skip).limit(limit).all()
    return {"total": total, "skip": skip, "limit": limit, "records": records}


def get_record(db: Session, record_id: int) -> FinancialRecord:
    """Fetch a single active record. 404 if it's been soft-deleted or doesn't exist."""
    record = db.query(FinancialRecord).filter(
        FinancialRecord.id == record_id,
        FinancialRecord.deleted_at == None,
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


def create_record(db: Session, data: RecordCreate, user_id: int) -> FinancialRecord:
    """Create a new financial record, linked to the creating user."""
    record = FinancialRecord(**data.model_dump(), created_by=user_id)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def update_record(db: Session, record_id: int, data: RecordUpdate) -> FinancialRecord:
    """Partially update a record. Validates type and amount if they're being changed."""
    record = get_record(db, record_id)

    updates = data.model_dump(exclude_none=True)
    if "type" in updates and updates["type"] not in ("income", "expense"):
        raise HTTPException(status_code=422, detail="type must be 'income' or 'expense'")
    if "amount" in updates and updates["amount"] <= 0:
        raise HTTPException(status_code=422, detail="amount must be greater than zero")

    for field, val in updates.items():
        setattr(record, field, val)

    record.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(record)
    return record


def delete_record(db: Session, record_id: int):
    """Soft delete — stamps deleted_at so the row stays in the DB for auditing."""
    record = get_record(db, record_id)
    record.deleted_at = datetime.now(timezone.utc)
    db.commit()
