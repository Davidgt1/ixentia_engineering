import os

import httpx
import pytest
from ixentia_auth import encode_token

os.environ["BOOTSTRAP_ADMIN_EMAIL"] = "admin@example.com"
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "ValidPassw0rd!"
os.environ["BOOTSTRAP_ORG_NAME"] = "Ixentia Demo"

from audit_app.application.consume import consume_event  # noqa: E402
from audit_app.infrastructure.db import reset_db as reset_audit  # noqa: E402
from audit_app.infrastructure.db import session_factory as audit_sessions  # noqa: E402
from audit_app.main import app as audit_app  # noqa: E402
from identity_app.application.service import bootstrap_admin, create_organization_user  # noqa: E402
from identity_app.infrastructure.db import reset_db as reset_identity  # noqa: E402
from identity_app.infrastructure.db import session_factory as identity_sessions  # noqa: E402
from identity_app.main import app as identity_app  # noqa: E402
from project_app.infrastructure.db import reset_db as reset_projects  # noqa: E402
from project_app.main import app as project_app  # noqa: E402

PASSWORD = "ValidPassw0rd!"


@pytest.fixture
async def identity():
    await reset_identity()
    async with identity_sessions()() as session:
        await bootstrap_admin(session)
    transport = httpx.ASGITransport(app=identity_app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as client:
        yield client


@pytest.fixture
async def projects():
    await reset_projects()
    transport = httpx.ASGITransport(app=project_app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as client:
        yield client


@pytest.fixture
async def audit():
    await reset_audit()
    transport = httpx.ASGITransport(app=audit_app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as client:
        yield client


async def _login(
    client: httpx.AsyncClient, email: str = "admin@example.com", password: str = PASSWORD
) -> httpx.Response:
    return await client.post("/api/v1/auth/login", json={"email": email, "password": password})


def _csrf(client: httpx.AsyncClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies.get("csrf_token", "")}


async def test_login_hides_unknown_user_and_password_hash(identity: httpx.AsyncClient) -> None:
    missing = await _login(identity, email="missing@example.com")
    wrong = await _login(identity, password="not-the-password")
    assert missing.status_code == 401
    assert wrong.status_code == 401
    assert missing.json()["detail"] == wrong.json()["detail"]
    ok = await _login(identity)
    assert ok.status_code == 200
    assert "password_hash" not in ok.text
    assert ok.json()["email"] == "admin@example.com"


async def test_login_lockout_keeps_the_same_message(identity: httpx.AsyncClient) -> None:
    for _ in range(5):
        response = await _login(identity, password="wrong-password-1")
        assert response.status_code == 401
        assert response.json()["detail"] == "Credenciales no validas"
    blocked = await _login(identity)
    assert blocked.status_code == 401
    assert blocked.json()["detail"] == "Credenciales no validas"


async def test_refresh_rotates_and_reuse_is_rejected(identity: httpx.AsyncClient) -> None:
    assert (await _login(identity)).status_code == 200
    first = identity.cookies.get("refresh_token")
    refreshed = await identity.post("/api/v1/auth/refresh", headers=_csrf(identity))
    assert refreshed.status_code == 200
    assert identity.cookies.get("refresh_token") != first
    identity.cookies.set("refresh_token", first, path="/api/v1/auth")
    reused = await identity.post("/api/v1/auth/refresh", headers=_csrf(identity))
    assert reused.status_code == 401


async def test_exchange_audience_and_csrf(identity: httpx.AsyncClient, jwt_keys: tuple[str, str]) -> None:
    assert (await _login(identity)).status_code == 200
    denied = await identity.post("/api/v1/auth/token", json={"audience": "project-service"})
    assert denied.status_code == 403
    exchanged = await identity.post(
        "/api/v1/auth/token",
        json={"audience": "project-service"},
        headers=_csrf(identity),
    )
    assert exchanged.status_code == 200
    assert "password_hash" not in exchanged.text
    extra = await identity.post(
        "/api/v1/auth/token",
        json={"audience": "project-service", "role": "admin"},
        headers=_csrf(identity),
    )
    assert extra.status_code == 422


async def test_user_list_omits_secret_and_viewer_cannot_create(identity: httpx.AsyncClient) -> None:
    assert (await _login(identity)).status_code == 200
    created = await identity.post(
        "/api/v1/users",
        json={
            "email": "viewer@example.com",
            "display_name": "Lector",
            "password": "AnotherPass12",
            "role": "viewer",
        },
        headers=_csrf(identity),
    )
    assert created.status_code == 201
    listed = await identity.get("/api/v1/users")
    assert listed.status_code == 200
    assert "password_hash" not in listed.text
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=identity_app),
        base_url="https://testserver",
    ) as viewer:
        assert (await _login(viewer, email="viewer@example.com", password="AnotherPass12")).status_code == 200
        forbidden = await viewer.post(
            "/api/v1/users",
            json={
                "email": "other@example.com",
                "display_name": "Otro",
                "password": "AnotherPass12",
                "role": "viewer",
            },
            headers=_csrf(viewer),
        )
        assert forbidden.status_code == 403


async def test_project_tenant_isolation_and_validation(
    identity: httpx.AsyncClient,
    projects: httpx.AsyncClient,
    jwt_keys: tuple[str, str],
) -> None:
    assert (await _login(identity)).status_code == 200
    token = identity.cookies.get("access_token")
    headers = {"Authorization": f"Bearer {token}"}
    created = await projects.post("/api/v1/projects", json={"code": "BT-1", "name": "Cuadro demo"}, headers=headers)
    assert created.status_code == 201
    project_id = created.json()["id"]
    assert "password_hash" not in created.text
    missing = await projects.get("/api/v1/projects")
    assert missing.status_code == 401
    invalid = await projects.post("/api/v1/projects", json={"code": "X", "name": "Y", "secret": "no"}, headers=headers)
    assert invalid.status_code == 422
    private, _public = jwt_keys
    foreign = encode_token(
        private_key=private,
        subject="00000000-0000-0000-0000-000000000099",
        tenant_id="00000000-0000-0000-0000-0000000000aa",
        audience="project-service",
        role="admin",
        ttl_seconds=120,
    )
    hidden = await projects.get("/api/v1/projects/" + project_id, headers={"Authorization": f"Bearer {foreign}"})
    assert hidden.status_code == 404
    async with identity_sessions()() as session:
        _user, membership = await create_organization_user(
            session,
            organization_name="Otra",
            email="other-admin@example.com",
            display_name="Otra",
            password="AnotherPass12",
            role="viewer",
        )
        other_tenant = membership.organization_id
    other = encode_token(
        private_key=private,
        subject=membership.user_id,
        tenant_id=other_tenant,
        audience="ixentia-edge",
        role="viewer",
        ttl_seconds=120,
    )
    forbidden = await projects.post(
        "/api/v1/projects",
        json={"code": "NO", "name": "No"},
        headers={"Authorization": f"Bearer {other}"},
    )
    assert forbidden.status_code == 403
    board = await projects.post(
        f"/api/v1/projects/{project_id}/boards",
        json={"tag": "CGP", "name": "General", "voltage_v": 400, "phases": 3},
        headers=headers,
    )
    assert board.status_code == 201
    circuit = await projects.post(
        f"/api/v1/projects/{project_id}/circuits",
        json={"board_id": board.json()["id"], "tag": "C1", "voltage_v": 230, "power_w": 1000},
        headers=headers,
    )
    assert circuit.status_code == 201


async def test_audit_is_idempotent_and_hidden_across_tenants(
    audit: httpx.AsyncClient, jwt_keys: tuple[str, str]
) -> None:
    private, _public = jwt_keys
    envelope = {
        "event_id": "11111111-1111-1111-1111-111111111111",
        "event_type": "audit.action.recorded",
        "event_version": 1,
        "occurred_at": "2026-12-05T12:00:00Z",
        "tenant_id": "22222222-2222-2222-2222-222222222222",
        "actor_id": "actor",
        "correlation_id": "33333333-3333-3333-3333-333333333333",
        "producer": "project-service",
        "payload": {"action": "project.created"},
    }
    async with audit_sessions()() as session:
        assert await consume_event(session, envelope) is True
    async with audit_sessions()() as session:
        assert await consume_event(session, envelope) is False
    admin = encode_token(
        private_key=private,
        subject="actor",
        tenant_id="22222222-2222-2222-2222-222222222222",
        audience="audit-service",
        role="admin",
        ttl_seconds=120,
    )
    listed = await audit.get("/api/v1/audit/events", headers={"Authorization": f"Bearer {admin}"})
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert "password_hash" not in listed.text
    other = encode_token(
        private_key=private,
        subject="actor",
        tenant_id="44444444-4444-4444-4444-444444444444",
        audience="audit-service",
        role="admin",
        ttl_seconds=120,
    )
    empty = await audit.get("/api/v1/audit/events", headers={"Authorization": f"Bearer {other}"})
    assert empty.status_code == 200
    assert empty.json() == []
    engineer = encode_token(
        private_key=private,
        subject="actor",
        tenant_id="22222222-2222-2222-2222-222222222222",
        audience="audit-service",
        role="engineer",
        ttl_seconds=120,
    )
    forbidden = await audit.get("/api/v1/audit/events", headers={"Authorization": f"Bearer {engineer}"})
    assert forbidden.status_code == 403
