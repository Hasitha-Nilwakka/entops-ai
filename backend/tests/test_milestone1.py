from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import desc

from app.api.deps import require_roles
from app.db.session import SessionLocal
from app.main import app
from app.models.governance import AuditLogs
from app.models.user import Users


# Test-only HR-gated route to exercise require_roles()
@app.get("/_test/hr-only")
def _hr_only_probe(user: Users = Depends(require_roles("hr"))) -> dict[str, str]:  # noqa: B008
    return {"email": user.email, "department": str(user.department)}


client = TestClient(app)


def _login(email: str, password: str = "nordic123") -> dict:
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_health_check_connected() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "connected"}


def test_login_valid_user() -> None:
    data = _login("astrid@nordicworks.example")
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str) and len(data["access_token"]) > 20
    assert data["user"]["email"] == "astrid@nordicworks.example"
    assert sorted(data["user"]["roles"]) == ["employee", "sales"]


def test_login_invalid_password() -> None:
    resp = client.post(
        "/auth/login",
        json={"email": "astrid@nordicworks.example", "password": "wrongpassword"},
    )
    assert resp.status_code == 401


def test_me_requires_auth() -> None:
    resp = client.get("/auth/me")
    assert resp.status_code in (401, 403)


def test_me_returns_verified_user_roles() -> None:
    token = _login("astrid@nordicworks.example")["access_token"]
    resp = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["email"] == "astrid@nordicworks.example"
    assert sorted(body["roles"]) == ["employee", "sales"]


def test_client_role_override_rejected() -> None:
    token = _login("astrid@nordicworks.example")["access_token"]
    resp = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}",
            "X-User-Role": "management",
        },
    )
    assert resp.status_code == 403


def test_personas_endpoint_hides_password_hash() -> None:
    resp = client.get("/auth/personas")
    assert resp.status_code == 200
    personas = resp.json()
    assert len(personas) >= 5
    emails = {p["email"] for p in personas}
    assert "astrid@nordicworks.example" in emails
    assert "ingrid@nordicworks.example" in emails
    for p in personas:
        assert "password_hash" not in p


def test_role_guard_blocks_unauthorized_and_logs_audit() -> None:
    astrid_token = _login("astrid@nordicworks.example")["access_token"]
    denied = client.get(
        "/_test/hr-only",
        headers={"Authorization": f"Bearer {astrid_token}"},
    )
    assert denied.status_code == 403

    with SessionLocal() as db:
        last_audit = (
            db.query(AuditLogs)
            .filter(AuditLogs.event_type == "access_denied")
            .order_by(desc(AuditLogs.created_at))
            .first()
        )
        assert last_audit is not None
        assert last_audit.resource_id == "/_test/hr-only"
        assert "hr" in last_audit.details_json["required_roles"]

    bjorn_token = _login("bjorn@nordicworks.example")["access_token"]
    allowed = client.get(
        "/_test/hr-only",
        headers={"Authorization": f"Bearer {bjorn_token}"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["email"] == "bjorn@nordicworks.example"
