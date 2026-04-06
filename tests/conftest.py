"""
Shared test fixtures. Each test function gets a fresh in-memory database
so tests don't bleed into each other.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from database import Base, get_db
from main import app
from models.user import User
from models.record import FinancialRecord
from utils.hashing import hash_password
from datetime import datetime

TEST_DB_URL = "sqlite:///:memory:"
# StaticPool ensures all connections (test session + HTTP handler) share the same
# in-memory database. Without it, each connection gets its own empty DB.
engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture()
def db():
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db):
    def override_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_db

    # Reset rate limiter storage before each test so tests don't interfere with each other.
    # All TestClient requests come from the same fake IP ("testclient"), so without this
    # the 10/min login limit hits after the 10th test.
    app.state.limiter._storage.reset()

    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# --- user fixtures ---

@pytest.fixture()
def admin_user(db):
    user = User(
        email="admin@test.com",
        username="admin",
        hashed_password=hash_password("password"),
        role="admin",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture()
def analyst_user(db):
    user = User(
        email="analyst@test.com",
        username="analyst",
        hashed_password=hash_password("password"),
        role="analyst",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture()
def viewer_user(db):
    user = User(
        email="viewer@test.com",
        username="viewer",
        hashed_password=hash_password("password"),
        role="viewer",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# --- token fixtures ---

@pytest.fixture()
def admin_token(client, admin_user):
    resp = client.post("/auth/login", data={"username": "admin", "password": "password"})
    return resp.json()["access_token"]


@pytest.fixture()
def analyst_token(client, analyst_user):
    resp = client.post("/auth/login", data={"username": "analyst", "password": "password"})
    return resp.json()["access_token"]


@pytest.fixture()
def viewer_token(client, viewer_user):
    resp = client.post("/auth/login", data={"username": "viewer", "password": "password"})
    return resp.json()["access_token"]


# --- helper to create a record directly in DB ---

def make_record(db, user_id, type="income", category="salary", amount=1000.0, notes="test", date=None):
    record = FinancialRecord(
        amount=amount,
        type=type,
        category=category,
        date=date or datetime(2024, 3, 15),
        notes=notes,
        created_by=user_id,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
