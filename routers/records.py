from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime
from database import get_db
from dependencies import get_current_user, require_admin
from services import records as record_service
from schemas.record import RecordCreate, RecordUpdate, RecordOut, PaginatedRecords
from models.user import User

router = APIRouter(prefix="/records", tags=["records"])


# All roles can read records — viewer, analyst, and admin
# Auth goes in `dependencies` here since we don't need the user object in the function body
@router.get("/", response_model=PaginatedRecords, dependencies=[Depends(get_current_user)])
def list_records(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    type: Optional[str] = Query(None, description="income or expense"),
    category: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    search: Optional[str] = Query(None, description="Search across category and notes"),
    db: Session = Depends(get_db),
):
    return record_service.get_records(db, skip, limit, type, category, date_from, date_to, search)


@router.get("/{record_id}", response_model=RecordOut, dependencies=[Depends(get_current_user)])
def get_record(record_id: int, db: Session = Depends(get_db)):
    return record_service.get_record(db, record_id)


# Only admins can create, update, or delete records
@router.post("/", response_model=RecordOut, status_code=201)
def create_record(data: RecordCreate, db: Session = Depends(get_db), current_user: User = Depends(require_admin)):
    return record_service.create_record(db, data, current_user.id)


@router.put("/{record_id}", response_model=RecordOut, dependencies=[Depends(require_admin)])
def update_record(record_id: int, data: RecordUpdate, db: Session = Depends(get_db)):
    return record_service.update_record(db, record_id, data)


@router.delete("/{record_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_record(record_id: int, db: Session = Depends(get_db)):
    record_service.delete_record(db, record_id)
