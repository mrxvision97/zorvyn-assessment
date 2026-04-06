"""Tests for financial records — CRUD, filtering, search, soft delete, and role access."""

import pytest
from tests.conftest import make_record


# --- create ---

def test_admin_can_create_record(client, admin_token):
    resp = client.post(
        "/records/",
        json={"amount": 1500.0, "type": "income", "category": "salary", "date": "2024-03-01T00:00:00"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["amount"] == 1500.0
    assert data["type"] == "income"
    assert data["category"] == "salary"


def test_viewer_cannot_create_record(client, viewer_token):
    resp = client.post(
        "/records/",
        json={"amount": 500.0, "type": "expense", "category": "rent", "date": "2024-03-01T00:00:00"},
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert resp.status_code == 403


def test_analyst_cannot_create_record(client, analyst_token):
    resp = client.post(
        "/records/",
        json={"amount": 200.0, "type": "expense", "category": "utilities", "date": "2024-03-01T00:00:00"},
        headers={"Authorization": f"Bearer {analyst_token}"},
    )
    assert resp.status_code == 403


# --- validation ---

def test_create_record_negative_amount(client, admin_token):
    resp = client.post(
        "/records/",
        json={"amount": -100.0, "type": "income", "category": "salary", "date": "2024-03-01T00:00:00"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 422


def test_create_record_invalid_type(client, admin_token):
    resp = client.post(
        "/records/",
        json={"amount": 100.0, "type": "gift", "category": "salary", "date": "2024-03-01T00:00:00"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 422


# --- read ---

def test_viewer_can_list_records(client, db, viewer_user, viewer_token, admin_user):
    make_record(db, admin_user.id)
    resp = client.get("/records/", headers={"Authorization": f"Bearer {viewer_token}"})
    assert resp.status_code == 200
    assert resp.json()["total"] == 1


def test_get_single_record(client, db, admin_user, admin_token):
    record = make_record(db, admin_user.id)
    resp = client.get(f"/records/{record.id}", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    assert resp.json()["id"] == record.id


def test_get_nonexistent_record(client, admin_token):
    resp = client.get("/records/9999", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 404


# --- filtering ---

def test_filter_by_type(client, db, admin_user, admin_token):
    make_record(db, admin_user.id, type="income")
    make_record(db, admin_user.id, type="expense")

    resp = client.get("/records/?type=income", headers={"Authorization": f"Bearer {admin_token}"})
    data = resp.json()
    assert data["total"] == 1
    assert data["records"][0]["type"] == "income"


def test_filter_by_category(client, db, admin_user, admin_token):
    make_record(db, admin_user.id, category="rent")
    make_record(db, admin_user.id, category="salary")

    resp = client.get("/records/?category=rent", headers={"Authorization": f"Bearer {admin_token}"})
    data = resp.json()
    assert data["total"] == 1
    assert data["records"][0]["category"] == "rent"


# --- search ---

def test_search_by_notes(client, db, admin_user, admin_token):
    make_record(db, admin_user.id, notes="quarterly bonus payment")
    make_record(db, admin_user.id, notes="monthly rent")

    resp = client.get("/records/?search=bonus", headers={"Authorization": f"Bearer {admin_token}"})
    data = resp.json()
    assert data["total"] == 1
    assert "bonus" in data["records"][0]["notes"]


def test_search_by_category(client, db, admin_user, admin_token):
    make_record(db, admin_user.id, category="healthcare")
    make_record(db, admin_user.id, category="entertainment")

    resp = client.get("/records/?search=health", headers={"Authorization": f"Bearer {admin_token}"})
    data = resp.json()
    assert data["total"] == 1
    assert data["records"][0]["category"] == "healthcare"


# --- pagination ---

def test_pagination(client, db, admin_user, admin_token):
    for _ in range(5):
        make_record(db, admin_user.id)

    resp = client.get("/records/?limit=2&skip=0", headers={"Authorization": f"Bearer {admin_token}"})
    data = resp.json()
    assert data["total"] == 5
    assert len(data["records"]) == 2

    resp2 = client.get("/records/?limit=2&skip=2", headers={"Authorization": f"Bearer {admin_token}"})
    assert len(resp2.json()["records"]) == 2


# --- update ---

def test_admin_can_update_record(client, db, admin_user, admin_token):
    record = make_record(db, admin_user.id, amount=500.0)
    resp = client.put(
        f"/records/{record.id}",
        json={"amount": 750.0},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["amount"] == 750.0


def test_viewer_cannot_update_record(client, db, admin_user, viewer_user, viewer_token):
    record = make_record(db, admin_user.id)
    resp = client.put(
        f"/records/{record.id}",
        json={"amount": 999.0},
        headers={"Authorization": f"Bearer {viewer_token}"},
    )
    assert resp.status_code == 403


# --- soft delete ---

def test_soft_delete(client, db, admin_user, admin_token):
    record = make_record(db, admin_user.id)

    # delete it
    resp = client.delete(f"/records/{record.id}", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 204

    # should be gone from the list
    resp2 = client.get("/records/", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp2.json()["total"] == 0

    # but the row still exists in the DB with deleted_at set
    db.refresh(record)
    assert record.deleted_at is not None


def test_deleted_record_returns_404(client, db, admin_user, admin_token):
    record = make_record(db, admin_user.id)
    client.delete(f"/records/{record.id}", headers={"Authorization": f"Bearer {admin_token}"})

    resp = client.get(f"/records/{record.id}", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 404
