"""Tests for dashboard summary — totals, categories, trends, recent activity, and role access."""

from tests.conftest import make_record
from datetime import datetime


def test_summary_empty_db(client, admin_token, admin_user):
    resp = client.get("/dashboard/summary", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_income"] == 0
    assert data["total_expenses"] == 0
    assert data["net_balance"] == 0


def test_summary_totals(client, db, admin_user, admin_token):
    make_record(db, admin_user.id, type="income", amount=3000.0)
    make_record(db, admin_user.id, type="income", amount=1000.0)
    make_record(db, admin_user.id, type="expense", amount=500.0)

    resp = client.get("/dashboard/summary", headers={"Authorization": f"Bearer {admin_token}"})
    data = resp.json()
    assert data["total_income"] == 4000.0
    assert data["total_expenses"] == 500.0
    assert data["net_balance"] == 3500.0


def test_summary_category_totals(client, db, admin_user, admin_token):
    make_record(db, admin_user.id, category="rent", amount=1200.0)
    make_record(db, admin_user.id, category="rent", amount=300.0)
    make_record(db, admin_user.id, category="salary", amount=5000.0)

    resp = client.get("/dashboard/summary", headers={"Authorization": f"Bearer {admin_token}"})
    cats = {c["category"]: c["total"] for c in resp.json()["category_totals"]}
    assert cats["rent"] == 1500.0
    assert cats["salary"] == 5000.0


def test_summary_recent_activity_limit(client, db, admin_user, admin_token):
    # create 15 records — recent should only return last 10
    for i in range(15):
        make_record(db, admin_user.id)

    resp = client.get("/dashboard/summary", headers={"Authorization": f"Bearer {admin_token}"})
    assert len(resp.json()["recent_activity"]) == 10


def test_summary_monthly_trends(client, db, admin_user, admin_token):
    # two records in Jan, one in Feb
    make_record(db, admin_user.id, type="income", amount=1000.0, date=datetime(2024, 1, 10))
    make_record(db, admin_user.id, type="expense", amount=200.0, date=datetime(2024, 1, 20))
    make_record(db, admin_user.id, type="income", amount=500.0, date=datetime(2024, 2, 5))

    resp = client.get("/dashboard/summary", headers={"Authorization": f"Bearer {admin_token}"})
    trends = {t["month"]: t for t in resp.json()["monthly_trends"]}
    assert "2024-01" in trends
    assert trends["2024-01"]["income"] == 1000.0
    assert trends["2024-01"]["expense"] == 200.0
    assert trends["2024-01"]["net"] == 800.0


def test_soft_deleted_records_excluded_from_summary(client, db, admin_user, admin_token):
    record = make_record(db, admin_user.id, type="income", amount=9999.0)

    # soft delete it
    client.delete(f"/records/{record.id}", headers={"Authorization": f"Bearer {admin_token}"})

    resp = client.get("/dashboard/summary", headers={"Authorization": f"Bearer {admin_token}"})
    # the deleted record shouldn't count
    assert resp.json()["total_income"] == 0


def test_viewer_can_see_summary(client, viewer_user, viewer_token, db, admin_user):
    make_record(db, admin_user.id)
    resp = client.get("/dashboard/summary", headers={"Authorization": f"Bearer {viewer_token}"})
    assert resp.status_code == 200


def test_viewer_cannot_see_category_breakdown(client, viewer_user, viewer_token):
    resp = client.get("/dashboard/summary/categories", headers={"Authorization": f"Bearer {viewer_token}"})
    assert resp.status_code == 403


def test_analyst_can_see_category_breakdown(client, analyst_user, analyst_token, db, admin_user):
    make_record(db, admin_user.id)
    resp = client.get("/dashboard/summary/categories", headers={"Authorization": f"Bearer {analyst_token}"})
    assert resp.status_code == 200
    assert "category_totals" in resp.json()


def test_analyst_can_see_trends(client, analyst_user, analyst_token, db, admin_user):
    make_record(db, admin_user.id)
    resp = client.get("/dashboard/summary/trends", headers={"Authorization": f"Bearer {analyst_token}"})
    assert resp.status_code == 200
    assert "monthly_trends" in resp.json()
