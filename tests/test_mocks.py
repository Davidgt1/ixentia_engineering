from pathlib import Path

import httpx
import yaml
from ixentia_auth import encode_token
from mock_vendor_app.main import app

ROOT = Path(__file__).resolve().parents[1]
SPECS = [
    ROOT / "apps/mock-vendor-service/caneco_bt/openapi.yaml",
    ROOT / "apps/mock-vendor-service/zwcad/openapi.yaml",
    ROOT / "apps/mock-vendor-service/menfis_go/openapi.yaml",
]


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver")


def _token(private: str, audience: str = "mock-vendor-service") -> str:
    return encode_token(
        private_key=private,
        subject="user-1",
        tenant_id="11111111-1111-1111-1111-111111111111",
        audience=audience,
        role="engineer",
    )


def test_openapi_paths_exist() -> None:
    registered = set(app.openapi()["paths"])
    for spec_path in SPECS:
        document = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
        for path in document["paths"]:
            assert path in registered


async def test_mock_requires_token() -> None:
    async with _client() as client:
        response = await client.get("/mock/caneco/v1/projects")
    assert response.status_code == 401


async def test_mock_rejects_wrong_audience(jwt_keys: tuple[str, str]) -> None:
    async with _client() as client:
        response = await client.get(
            "/mock/caneco/v1/projects",
            headers={"Authorization": f"Bearer {_token(jwt_keys[0], 'project-service')}"},
        )
    assert response.status_code == 401


async def test_caneco_fixture_is_not_a_real_calculation(jwt_keys: tuple[str, str]) -> None:
    headers = {"Authorization": f"Bearer {_token(jwt_keys[0])}"}
    async with _client() as client:
        created = await client.post(
            "/mock/caneco/v1/projects/CBT-DEMO-001/calculation-runs",
            headers=headers,
            json={"circuit_ids": ["C1"], "is_real_calculation": True},
        )
        ok = await client.post(
            "/mock/caneco/v1/projects/CBT-DEMO-001/calculation-runs",
            headers=headers,
            json={"circuit_ids": ["C1"]},
        )
    assert created.status_code == 422
    body = ok.json()
    assert ok.status_code == 200
    assert body["mock"] is True
    assert body["provider_mode"] == "MOCK"
    assert body["is_real_calculation"] is False
    assert body["engine"] == "IXENTIA_MOCK_ONLY"
    assert "validez tecnica" in body["warning"]


async def test_dxf_and_bc3_are_synthetic(jwt_keys: tuple[str, str]) -> None:
    headers = {"Authorization": f"Bearer {_token(jwt_keys[0])}"}
    async with _client() as client:
        dxf = await client.get("/mock/zwcad/v1/drawings/ZWCAD-DEMO-001/exports/dxf", headers=headers)
        generated = await client.post(
            "/mock/zwcad/v1/drawings/ZWCAD-DEMO-001/generate-unifilar",
            headers=headers,
        )
        bc3 = await client.get("/mock/menfis-go/v1/budgets/MGO-DEMO-001/exports/bc3", headers=headers)
        checked = await client.post(
            "/mock/menfis-go/v1/imports/bc3/validate",
            headers=headers,
            json={"content": bc3.text},
        )
    assert dxf.status_code == 200
    assert b"MOCK ONLY" in dxf.content
    assert dxf.headers["x-electrically-valid"] == "false"
    assert generated.json()["electrically_valid"] is False
    assert checked.status_code == 200
    assert checked.json()["full_validation"] is False
    assert checked.json()["total"] == 125.0
