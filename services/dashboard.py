from sqlalchemy.orm import Session
from models.record import FinancialRecord
from collections import defaultdict


def get_summary(db: Session) -> dict:
    """
    Build the full dashboard payload in one go.

    Pulls all active records, then does the aggregation in Python.
    For a larger dataset you'd push this into SQL with func.sum/group_by,
    but for this scope it's readable and fast enough.
    """
    all_records = (
        db.query(FinancialRecord)
        .filter(FinancialRecord.deleted_at == None)
        .all()
    )

    total_income = sum(r.amount for r in all_records if r.type == "income")
    total_expenses = sum(r.amount for r in all_records if r.type == "expense")

    # category totals across all record types
    cat_map: dict[str, float] = defaultdict(float)
    for r in all_records:
        cat_map[r.category] += r.amount
    category_totals = [
        {"category": k, "total": round(v, 2)}
        for k, v in sorted(cat_map.items())
    ]

    # last 10 by date
    recent_sorted = sorted(all_records, key=lambda r: r.date, reverse=True)[:10]
    recent_activity = [
        {
            "id": r.id,
            "amount": r.amount,
            "type": r.type,
            "category": r.category,
            "date": r.date,
            "notes": r.notes,
        }
        for r in recent_sorted
    ]

    # monthly trends — group by YYYY-MM
    monthly: dict[str, dict] = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
    for r in all_records:
        key = r.date.strftime("%Y-%m")
        monthly[key][r.type] += r.amount

    monthly_trends = [
        {
            "month": month,
            "income": round(data["income"], 2),
            "expense": round(data["expense"], 2),
            "net": round(data["income"] - data["expense"], 2),
        }
        for month, data in sorted(monthly.items())
    ]

    return {
        "total_income": round(total_income, 2),
        "total_expenses": round(total_expenses, 2),
        "net_balance": round(total_income - total_expenses, 2),
        "category_totals": category_totals,
        "recent_activity": recent_activity,
        "monthly_trends": monthly_trends,
    }
