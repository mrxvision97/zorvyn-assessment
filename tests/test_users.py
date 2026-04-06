"""Tests for user management — CRUD and role-based access."""


def test_admin_can_list_users(client, admin_user, admin_token):
    resp = client.get("/users/", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_viewer_cannot_list_users(client, viewer_user, viewer_token):
    resp = client.get("/users/", headers={"Authorization": f"Bearer {viewer_token}"})
    assert resp.status_code == 403


def test_admin_can_create_user(client, admin_token):
    resp = client.post(
        "/users/",
        json={"email": "new@test.com", "username": "newuser", "password": "pass123", "role": "viewer"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201
    assert resp.json()["username"] == "newuser"
    assert resp.json()["role"] == "viewer"


def test_create_user_duplicate_email(client, admin_token, admin_user):
    resp = client.post(
        "/users/",
        json={"email": "admin@test.com", "username": "another", "password": "pass", "role": "viewer"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 409


def test_create_user_invalid_role(client, admin_token):
    resp = client.post(
        "/users/",
        json={"email": "x@test.com", "username": "xuser", "password": "pass", "role": "superuser"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 422


def test_admin_can_update_user_role(client, db, admin_token, viewer_user):
    resp = client.put(
        f"/users/{viewer_user.id}",
        json={"role": "analyst"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "analyst"


def test_admin_can_deactivate_user(client, db, admin_token, viewer_user):
    resp = client.put(
        f"/users/{viewer_user.id}",
        json={"is_active": False},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False


def test_get_nonexistent_user(client, admin_token):
    resp = client.get("/users/9999", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 404


def test_viewer_can_see_own_profile(client, viewer_user, viewer_token):
    resp = client.get("/users/me", headers={"Authorization": f"Bearer {viewer_token}"})
    assert resp.status_code == 200
    assert resp.json()["username"] == "viewer"
