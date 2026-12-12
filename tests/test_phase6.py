import httpx
import pytest
from budget_app.infrastructure.store import reset_db
from budget_app.main import app as budget_app
from integration_app.main import app as integration_app
from ixentia_auth import encode_token

TENANT = "22222222-2222-2222-2222-222222222222"
PROJECT = "11111111-1111-1111-1111-111111111111"
BC3 = "~V|Ixentia|FIEBDC-3/2020|demo|\n~D|CAP01\\PART01|ud|Punto de luz ficticio|10|12.50|2026|0|\n"


def _headers(private: str, audience: str, role: str = "engineer") -> dict[str, str]:
    token = encode_token(
        private_key=private,
        subject="user-1",
        tenant_id=TENANT,
        audience=audience,
        role=role,
        ttl_seconds=120,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def client():
    await reset_db()
    http = httpx.AsyncClient(transport=httpx.ASGITransport(app=budget_app), base_url="https://testserver")
    async with http:
        yield http


async def test_amount_must_match_and_bc3_is_not_certified(client: httpx.AsyncClient, jwt_keys: tuple[str, str]) -> None:
    private, _public = jwt_keys
    headers = _headers(private, "budget-service")
    bad = await client.post(
        "/api/v1/budgets/items",
        json={
            "project_id": PROJECT,
            "chapter": "01",
            "code": "P1",
            "description": "Punto",
            "unit": "ud",
            "quantity": 10,
            "unit_price": 12.5,
            "amount": 100,
        },
        headers=headers,
    )
    assert bad.status_code == 422
    imported = await client.post(
        "/api/v1/budgets/import/bc3",
        json={"project_id": PROJECT, "content": BC3},
        headers=headers,
    )
    assert imported.status_code == 201
    assert imported.json()["total"] == 125.0
    assert imported.json()["full_validation"] is False
    exported = await client.get(f"/api/v1/budgets/export/csv?project_id={PROJECT}", headers=headers)
    assert exported.status_code == 200
    assert "125" in exported.text
    listed = await client.get(f"/api/v1/budgets/items?project_id={PROJECT}", headers=headers)
    assert listed.status_code == 200
    assert listed.json()[0]["code"] == "PART01"
    forbidden = await client.post(
        "/api/v1/budgets/items",
        json={
            "project_id": PROJECT,
            "chapter": "01",
            "code": "P2",
            "description": "Otro",
            "unit": "ud",
            "quantity": 1,
            "unit_price": 1,
            "amount": 1,
        },
        headers=_headers(private, "budget-service", role="viewer"),
    )
    assert forbidden.status_code == 403


async def test_menfis_adapter_marks_mock(jwt_keys: tuple[str, str]) -> None:
    private, _public = jwt_keys
    headers = _headers(private, "integration-service")
    http = httpx.AsyncClient(transport=httpx.ASGITransport(app=integration_app), base_url="https://testserver")
    async with http:
        response = await http.post("/api/v1/integrations/menfis/budgets", json={"content": BC3}, headers=headers)
    assert response.status_code == 201
    assert response.json()["full_validation"] is False
    assert response.json()["mock"] is True
