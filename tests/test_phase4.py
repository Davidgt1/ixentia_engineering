import httpx
import pytest
from engineering_app.infrastructure.store import reset_db as reset_engineering
from engineering_app.main import app as engineering_app
from integration_app.main import app as integration_app
from ixentia_auth import encode_token
from quality_app.infrastructure.store import reset_db as reset_quality
from quality_app.main import app as quality_app

TENANT = "22222222-2222-2222-2222-222222222222"
OTHER = "33333333-3333-3333-3333-333333333333"
PROJECT = "11111111-1111-1111-1111-111111111111"


def _headers(private: str, audience: str, role: str = "engineer", tenant: str = TENANT) -> dict[str, str]:
    token = encode_token(
        private_key=private,
        subject="user-1",
        tenant_id=tenant,
        audience=audience,
        role=role,
        ttl_seconds=120,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def clients():
    await reset_engineering()
    await reset_quality()
    integration = httpx.AsyncClient(transport=httpx.ASGITransport(app=integration_app), base_url="https://testserver")
    engineering = httpx.AsyncClient(transport=httpx.ASGITransport(app=engineering_app), base_url="https://testserver")
    quality = httpx.AsyncClient(transport=httpx.ASGITransport(app=quality_app), base_url="https://testserver")
    async with integration, engineering, quality:
        yield integration, engineering, quality


async def test_caneco_mock_blocks_metadata_and_client_results(clients, jwt_keys: tuple[str, str]) -> None:
    integration, _engineering, _quality = clients
    private, _public = jwt_keys
    headers = _headers(private, "integration-service")
    ok = await integration.post("/api/v1/integrations/caneco/jobs", json={"project_code": "BT-1"}, headers=headers)
    assert ok.status_code == 201
    assert ok.json()["electrically_valid"] is False
    assert ok.json()["mock"] is True
    blocked = await integration.post(
        "/api/v1/integrations/caneco/jobs",
        json={"project_code": "BT-1", "callback_url": "http://169.254.169.254/latest"},
        headers=headers,
    )
    assert blocked.status_code == 422
    extra = await integration.post(
        "/api/v1/integrations/caneco/jobs",
        json={"project_code": "BT-1", "results": {"ok": True}},
        headers=headers,
    )
    assert extra.status_code == 422


async def test_calculation_is_never_validated(clients, jwt_keys: tuple[str, str]) -> None:
    _integration, engineering, _quality = clients
    private, _public = jwt_keys
    headers = _headers(private, "engineering-service")
    created = await engineering.post(
        "/api/v1/calculations",
        json={"project_id": PROJECT, "power_w": 0, "length_m": 12, "voltage_v": 230},
        headers=headers,
    )
    assert created.status_code == 201
    assert created.json()["status"] == "incomplete"
    assert created.json()["is_engineering_validated"] is False
    hidden = await engineering.get(
        f"/api/v1/calculations/{created.json()['id']}",
        headers=_headers(private, "engineering-service", tenant=OTHER),
    )
    assert hidden.status_code == 404


async def test_requirement_approval_and_roles(clients, jwt_keys: tuple[str, str]) -> None:
    _integration, _engineering, quality = clients
    private, _public = jwt_keys
    created = await quality.post(
        "/api/v1/requirements",
        json={"project_id": PROJECT, "code": "R1", "description": "Circuito de alumbrado"},
        headers=_headers(private, "quality-service"),
    )
    assert created.status_code == 201
    forbidden = await quality.post(
        "/api/v1/approvals",
        json={"requirement_id": created.json()["id"], "decision": "approved"},
        headers=_headers(private, "quality-service", role="engineer"),
    )
    assert forbidden.status_code == 403
    approved = await quality.post(
        "/api/v1/approvals",
        json={"requirement_id": created.json()["id"], "decision": "approved"},
        headers=_headers(private, "quality-service", role="reviewer"),
    )
    assert approved.status_code == 201
    missing = await quality.get("/api/v1/requirements")
    assert missing.status_code == 401
    listed = await quality.get("/api/v1/requirements", headers=_headers(private, "quality-service"))
    assert listed.status_code == 200
    assert listed.json()[0]["code"] == "R1"
    foreign = await quality.get("/api/v1/requirements", headers=_headers(private, "quality-service", tenant=OTHER))
    assert foreign.json() == []
