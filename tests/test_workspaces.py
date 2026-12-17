import os

import httpx
import pytest

os.environ["BOOTSTRAP_ADMIN_EMAIL"] = "admin@example.com"
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "ValidPassw0rd!"
os.environ["BOOTSTRAP_ORG_NAME"] = "Ixentia Demo"

from identity_app.application.service import bootstrap_admin, create_organization_user  # noqa: E402
from identity_app.infrastructure.db import reset_db as reset_identity  # noqa: E402
from identity_app.infrastructure.db import session_factory as identity_sessions  # noqa: E402
from identity_app.main import app as identity_app  # noqa: E402

PASSWORD = "ValidPassw0rd!"


@pytest.fixture
async def identity():
    await reset_identity()
    async with identity_sessions()() as session:
        await bootstrap_admin(session)
    transport = httpx.ASGITransport(app=identity_app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as client:
        yield client


def _csrf(client: httpx.AsyncClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies.get("csrf_token", "")}


async def _login(client: httpx.AsyncClient, email: str = "admin@example.com") -> httpx.Response:
    return await client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})


async def test_workspace_is_a_new_tenant_and_login_stays_on_the_first(identity: httpx.AsyncClient) -> None:
    assert (await identity.get("/api/v1/auth/workspaces")).status_code == 401
    assert (await identity.post("/api/v1/auth/workspaces", json={"name": "Local"})).status_code == 401
    admin = await _login(identity)
    original = admin.json()["tenant_id"]
    assert (await identity.post("/api/v1/auth/workspaces", json={"name": "Local"})).status_code == 403
    created = await identity.post(
        "/api/v1/auth/workspaces", json={"name": "Local nuevo"}, headers=_csrf(identity)
    )
    assert created.status_code == 201
    assert created.json()["current"] is False
    assert "tenant_key" not in created.text
    listed = await identity.get("/api/v1/auth/workspaces")
    assert listed.status_code == 200
    assert [item["current"] for item in listed.json()] == [True, False]
    opened = await identity.post(f"/api/v1/auth/workspaces/{created.json()['id']}/open", headers=_csrf(identity))
    assert opened.status_code == 200
    assert opened.json()["tenant_id"] == created.json()["id"]
    assert opened.json()["tenant_id"] != original
    again = await _login(identity)
    assert again.json()["tenant_id"] == original


async def test_workspace_rejects_extra_fields_viewers_and_foreign_ids(identity: httpx.AsyncClient) -> None:
    await _login(identity)
    extra = await identity.post(
        "/api/v1/auth/workspaces",
        json={"name": "Local", "tenant_id": "00000000-0000-0000-0000-000000000000"},
        headers=_csrf(identity),
    )
    assert extra.status_code == 422
    missing = await identity.post("/api/v1/auth/workspaces/no-es-un-id/open", headers=_csrf(identity))
    assert missing.status_code == 404
    admin = (await identity.get("/api/v1/auth/me")).json()
    async with identity_sessions()() as session:
        await create_organization_user(
            session,
            organization_name="",
            email="viewer@example.com",
            display_name="Lector",
            password=PASSWORD,
            role="viewer",
            organization_id=admin["tenant_id"],
        )
        await create_organization_user(
            session,
            organization_name="Otra",
            email="other@example.com",
            display_name="Otra",
            password=PASSWORD,
            role="admin",
        )
    own = await identity.post("/api/v1/auth/workspaces", json={"name": "Aislado"}, headers=_csrf(identity))
    assert own.status_code == 201
    await _login(identity, "viewer@example.com")
    forbidden = await identity.post("/api/v1/auth/workspaces", json={"name": "No"}, headers=_csrf(identity))
    assert forbidden.status_code == 403
    await _login(identity, "other@example.com")
    foreign = await identity.post(f"/api/v1/auth/workspaces/{own.json()['id']}/open", headers=_csrf(identity))
    assert foreign.status_code == 404
    assert "Aislado" not in foreign.text


async def test_profile_password_and_workspace_name_stay_on_the_token(identity: httpx.AsyncClient) -> None:
    assert (await identity.post("/api/v1/auth/profile", json={"display_name": "A", "email": "a@b.co", "current_password": "x"})).status_code == 401
    await _login(identity)
    extra = await identity.post(
        "/api/v1/auth/profile",
        json={"display_name": "Ana", "email": "admin@example.com", "current_password": PASSWORD, "role": "admin"},
        headers=_csrf(identity),
    )
    assert extra.status_code == 422
    wrong = await identity.post(
        "/api/v1/auth/profile",
        json={"display_name": "Ana", "email": "admin@example.com", "current_password": "no-es-la-clave"},
        headers=_csrf(identity),
    )
    assert wrong.status_code == 401
    renamed = await identity.post(
        "/api/v1/auth/profile",
        json={"display_name": "Ana Torres", "email": "ana@example.com", "current_password": PASSWORD},
        headers=_csrf(identity),
    )
    assert renamed.status_code == 200
    assert renamed.json()["email"] == "ana@example.com"
    assert renamed.json()["display_name"] == "Ana Torres"
    assert "password" not in renamed.text
    short = await identity.post(
        "/api/v1/auth/password",
        json={"current_password": PASSWORD, "new_password": "corta"},
        headers=_csrf(identity),
    )
    assert short.status_code == 422
    changed = await identity.post(
        "/api/v1/auth/password",
        json={"current_password": PASSWORD, "new_password": "OtraClave2026!"},
        headers=_csrf(identity),
    )
    assert changed.status_code == 200
    assert changed.json() == {"status": "ok"}
    old = await identity.post("/api/v1/auth/login", json={"email": "ana@example.com", "password": PASSWORD})
    assert old.status_code == 401
    fresh = await identity.post("/api/v1/auth/login", json={"email": "ana@example.com", "password": "OtraClave2026!"})
    assert fresh.status_code == 200
    created = await identity.post("/api/v1/auth/workspaces", json={"name": "Taller"}, headers=_csrf(identity))
    assert created.status_code == 201
    edited = await identity.post(
        f"/api/v1/auth/workspaces/{created.json()['id']}/name",
        json={"name": "Taller norte"},
        headers=_csrf(identity),
    )
    assert edited.status_code == 200
    assert edited.json()["name"] == "Taller norte"
    assert "tenant_key" not in edited.text
    missing = await identity.post(
        "/api/v1/auth/workspaces/no-es-un-id/name",
        json={"name": "Otro"},
        headers=_csrf(identity),
    )
    assert missing.status_code == 404
