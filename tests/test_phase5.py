import httpx
import pytest
from engineering_app.infrastructure.store import reset_db
from engineering_app.main import app as engineering_app
from integration_app.main import app as integration_app
from ixentia_auth import encode_token

TENANT = "22222222-2222-2222-2222-222222222222"
PROJECT = "11111111-1111-1111-1111-111111111111"


def _headers(private: str, audience: str, tenant: str = TENANT) -> dict[str, str]:
    token = encode_token(
        private_key=private,
        subject="user-1",
        tenant_id=tenant,
        audience=audience,
        role="engineer",
        ttl_seconds=120,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def clients():
    await reset_db()
    engineering = httpx.AsyncClient(transport=httpx.ASGITransport(app=engineering_app), base_url="https://testserver")
    integration = httpx.AsyncClient(transport=httpx.ASGITransport(app=integration_app), base_url="https://testserver")
    async with engineering, integration:
        yield engineering, integration


async def test_mock_drawing_is_not_electrically_valid(clients, jwt_keys: tuple[str, str]) -> None:
    engineering, integration = clients
    private, _public = jwt_keys
    created = await engineering.post(
        "/api/v1/drawings",
        json={"project_id": PROJECT, "drawing_number": "EL-001", "layers": ["UNIFILAR"]},
        headers=_headers(private, "engineering-service"),
    )
    assert created.status_code == 201
    assert created.json()["electrically_valid"] is False
    downloaded = await engineering.get(
        f"/api/v1/drawings/{created.json()['id']}/dxf",
        headers=_headers(private, "engineering-service"),
    )
    assert downloaded.status_code == 200
    assert downloaded.headers["x-electrically-valid"] == "false"
    assert "MOCK ONLY" in downloaded.text
    hidden = await engineering.get(
        f"/api/v1/drawings/{created.json()['id']}/dxf",
        headers=_headers(private, "engineering-service", "33333333-3333-3333-3333-333333333333"),
    )
    assert hidden.status_code == 404
    exported = await integration.post(
        "/api/v1/integrations/zwcad/drawings",
        json={"project_code": "EL-001"},
        headers=_headers(private, "integration-service"),
    )
    assert exported.status_code == 201
    assert exported.json()["electrically_valid"] is False
