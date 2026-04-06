"""Tests for authentication — login, bad credentials, inactive users."""


def test_login_success(client, admin_user):
    resp = client.post("/auth/login", data={"username": "admin", "password": "password"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client, admin_user):
    resp = client.post("/auth/login", data={"username": "admin", "password": "wrongpass"})
    assert resp.status_code == 401


def test_login_wrong_username(client, admin_user):
    resp = client.post("/auth/login", data={"username": "nobody", "password": "password"})
    assert resp.status_code == 401


def test_login_inactive_user(client, db, admin_user):
    # deactivate the user and try to log in
    admin_user.is_active = False
    db.commit()

    resp = client.post("/auth/login", data={"username": "admin", "password": "password"})
    assert resp.status_code == 401


def test_get_me(client, admin_token):
    resp = client.get("/users/me", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    assert resp.json()["username"] == "admin"
    assert resp.json()["role"] == "admin"


def test_protected_route_without_token(client):
    resp = client.get("/records/")
    assert resp.status_code == 401
