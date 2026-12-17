import httpx
import pytest
from agent_app.application.premises import pending_lines
from ixentia_auth import encode_token
from project_app.infrastructure.db import reset_db
from project_app.main import app

TENANT = "22222222-2222-2222-2222-222222222222"
OTHER = "33333333-3333-3333-3333-333333333333"


@pytest.fixture
async def client():
    await reset_db()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as http:
        yield http


def _headers(private: str, role: str = "engineer", tenant: str = TENANT, subject: str = "user-1") -> dict[str, str]:
    token = encode_token(
        private_key=private, subject=subject, tenant_id=tenant, audience="project-service", role=role, ttl_seconds=120
    )
    return {"Authorization": f"Bearer {token}"}


async def _project_with_circuit(client: httpx.AsyncClient, private: str) -> tuple[str, str]:
    project = await client.post(
        "/api/v1/projects",
        json={"code": "IX-PEM", "name": "PEM", "building_use": "comercial"},
        headers=_headers(private),
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]
    assert project.json()["pem_version"] == 1
    board = await client.post(
        f"/api/v1/projects/{project_id}/boards",
        json={"tag": "CG", "name": "General", "voltage_v": 230, "phases": 1},
        headers=_headers(private),
    )
    circuit = await client.post(
        f"/api/v1/projects/{project_id}/circuits",
        json={"board_id": board.json()["id"], "tag": "C1", "voltage_v": 230, "power_w": 3450, "length_m": 40},
        headers=_headers(private),
    )
    assert circuit.status_code == 201, circuit.text
    return project_id, circuit.json()["id"]


async def test_pem_operations_check_version_role_and_values(
    client: httpx.AsyncClient, jwt_keys: tuple[str, str]
) -> None:
    private, _public = jwt_keys
    project_id, circuit_id = await _project_with_circuit(client, private)
    pem = (await client.get(f"/api/v1/projects/{project_id}/pem", headers=_headers(private))).json()
    assert pem["project"]["pem_version"] == 1
    assert pem["circuits"][0]["section_mm2"] is None
    operation = {
        "base_version": 1,
        "operation": "set_circuit_section",
        "target_id": circuit_id,
        "value": 6,
        "proposal_id": None,
    }
    url = f"/api/v1/projects/{project_id}/pem/operations"
    assert (await client.post(url, json=operation, headers=_headers(private))).status_code == 403
    assert (
        await client.post(url, json={**operation, "value": 7}, headers=_headers(private, "reviewer"))
    ).status_code == 422
    assert (
        await client.post(url, json={**operation, "extra": 1}, headers=_headers(private, "reviewer"))
    ).status_code == 422
    applied = await client.post(url, json=operation, headers=_headers(private, "reviewer", subject="rev-1"))
    assert applied.status_code == 201, applied.text
    assert applied.json()["version"] == 2
    assert applied.json()["before"] == {"section_mm2": None} and applied.json()["after"] == {"section_mm2": 6.0}
    assert (await client.post(url, json=operation, headers=_headers(private, "reviewer"))).status_code == 409
    changes = (await client.get(f"/api/v1/projects/{project_id}/pem/changes", headers=_headers(private))).json()
    assert [item["actor_id"] for item in changes] == ["rev-1"]
    pem = (await client.get(f"/api/v1/projects/{project_id}/pem", headers=_headers(private))).json()
    assert pem["project"]["pem_version"] == 2 and pem["circuits"][0]["section_mm2"] == 6.0
    foreign = await client.get(f"/api/v1/projects/{project_id}/pem", headers=_headers(private, tenant=OTHER))
    assert foreign.status_code == 404
    foreign_op = await client.post(
        url, json={**operation, "base_version": 2}, headers=_headers(private, "admin", tenant=OTHER)
    )
    assert foreign_op.status_code == 404


def _complete(apply: bool = True) -> dict:
    return {
        "apply": apply,
        "intent": "Legalizar el bar que ya está montado",
        "procedure": "legalizacion",
        "building_use": "bar",
        "use_note": "",
        "holder": "Titular de prueba",
        "author": "Ingeniero de prueba",
        "cadastral_ref": "1234567AB1234C0001",
        "place": "Madrid",
        "voltage_v": 400,
        "phases": 3,
        "earthing": "TT",
        "simultaneity": 0.8,
        "area_m2": 120,
        "lighting": "si",
        "emergency": "no",
        "plans": "si",
        "loads": [{"name": "horno", "power_w": 7000, "length_m": 12, "phases": 1}],
    }


async def test_premises_ask_until_complete_and_do_not_invent_a_section(
    client: httpx.AsyncClient, jwt_keys: tuple[str, str]
) -> None:
    private, _public = jwt_keys
    created = await client.post(
        "/api/v1/projects", json={"code": "IX-NEW", "name": "Nuevo"}, headers=_headers(private)
    )
    assert created.status_code == 201, created.text
    project_id = created.json()["id"]
    url = f"/api/v1/projects/{project_id}/premises"
    assert (await client.post(url, json=_complete())).status_code == 401
    assert (await client.post(url, json=_complete(), headers={"Authorization": "Bearer no-es-un-token"})).status_code == 401
    wrong_audience = encode_token(
        private_key=private,
        subject="user-1",
        tenant_id=TENANT,
        audience="identity-service",
        role="engineer",
        ttl_seconds=120,
    )
    assert (await client.post(url, json=_complete(), headers={"Authorization": f"Bearer {wrong_audience}"})).status_code == 401
    assert (await client.post(url, json=_complete(), headers=_headers(private, "viewer"))).status_code == 403
    assert (await client.post(url, json=_complete(), headers=_headers(private, "reviewer"))).status_code == 403
    assert (await client.post(url, json={**_complete(), "extra": True}, headers=_headers(private))).status_code == 422
    assert (
        await client.post(url, json={**_complete(), "intent": "x" * 2001}, headers=_headers(private))
    ).status_code == 422
    assert (await client.post(url, json=_complete(), headers=_headers(private, tenant=OTHER))).status_code == 404

    empty = (await client.get(f"/api/v1/projects/{project_id}/pem", headers=_headers(private))).json()
    stored = dict(empty["premises"])
    pending = stored.pop("pending")
    assert pending == pending_lines(stored)
    assert any(line.startswith("Titular:") for line in pending)

    partial = await client.post(
        url,
        json={"apply": False, "intent": "Legalizar el bar que ya está montado", "procedure": "legalizacion", "building_use": "bar"},
        headers=_headers(private),
    )
    assert partial.status_code == 200, partial.text
    assert partial.json()["circuits"] == []
    view = dict(partial.json()["premises"])
    assert view.pop("pending") == pending_lines(view)
    assert "Titular de prueba" not in partial.text

    applied = await client.post(url, json=_complete(), headers=_headers(private))
    assert applied.status_code == 200, applied.text
    body = applied.json()
    assert body["premises"]["pending"] == []
    assert body["project"]["building_use"] == "bar"
    assert body["project"]["region"] == "Madrid"
    assert body["project"]["pem_version"] == 2
    assert body["boards"][0]["tag"] == "CGD"
    assert body["boards"][0]["voltage_v"] == 400
    circuit = body["circuits"][0]
    assert circuit["description"] == "horno"
    assert circuit["power_w"] == 7000
    assert circuit["section_mm2"] is None
    assert circuit["protection_a"] is None
    assert "password" not in applied.text
    again = await client.post(url, json=_complete(), headers=_headers(private))
    assert again.status_code == 409
