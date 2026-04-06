from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class CategoryTotal(BaseModel):
    category: str
    total: float


class MonthlyTrend(BaseModel):
    month: str      # "YYYY-MM"
    income: float
    expense: float
    net: float


class RecentActivity(BaseModel):
    id: int
    amount: float
    type: str
    category: str
    date: datetime
    notes: Optional[str]


class DashboardSummary(BaseModel):
    total_income: float
    total_expenses: float
    net_balance: float
    category_totals: list[CategoryTotal]
    recent_activity: list[RecentActivity]
    monthly_trends: list[MonthlyTrend]
