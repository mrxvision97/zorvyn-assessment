from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from dependencies import get_current_user, require_analyst
from services import dashboard as dash_service
from schemas.dashboard import DashboardSummary
router = APIRouter(prefix="/dashboard", tags=["dashboard"])


# All logged-in users can see the full summary.
# Auth goes in `dependencies` here because we don't need the user object,
# we just want FastAPI to run the check and block the request if unauthenticated.
@router.get("/summary", response_model=DashboardSummary, dependencies=[Depends(get_current_user)])
def get_summary(db: Session = Depends(get_db)):
    return dash_service.get_summary(db)


# Analyst and admin only — more detailed breakdowns
@router.get("/summary/categories", dependencies=[Depends(require_analyst)])
def get_category_breakdown(db: Session = Depends(get_db)):
    data = dash_service.get_summary(db)
    return {"category_totals": data["category_totals"]}


@router.get("/summary/trends", dependencies=[Depends(require_analyst)])
def get_monthly_trends(db: Session = Depends(get_db)):
    data = dash_service.get_summary(db)
    return {"monthly_trends": data["monthly_trends"]}


@router.get("/summary/recent", dependencies=[Depends(get_current_user)])
def get_recent_activity(db: Session = Depends(get_db)):
    data = dash_service.get_summary(db)
    return {"recent_activity": data["recent_activity"]}
