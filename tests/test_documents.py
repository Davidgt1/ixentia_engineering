import io

import httpx
import pytest
from document_app.infrastructure.db import reset_db
from document_app.main import app
from ixentia_auth import encode_token
from pypdf import PdfWriter

PROJECT = "11111111-1111-1111-1111-111111111111"
TENANT = "22222222-2222-2222-2222-222222222222"
OTHER = "33333333-3333-3333-3333-333333333333"


def _pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def _token(private: str, tenant: str, role: str = "engineer") -> dict[str, str]:
    value = encode_token(
        private_key=private,
        subject="user-1",
        tenant_id=tenant,
        audience="document-service",
        role=role,
        ttl_seconds=120,
    )
    return {"Authorization": f"Bearer {value}"}


@pytest.fixture
async def client():
    await reset_db()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as http:
        yield http


async def test_upload_processes_and_hides_other_tenants(client: httpx.AsyncClient, jwt_keys: tuple[str, str]) -> None:
    private, _public = jwt_keys
    headers = _token(private, TENANT)
    payload = _pdf()
    created = await client.post(
        "/api/v1/documents",
        data={"project_id": PROJECT},
        files={"upload": ("memoria.pdf", payload, "application/pdf")},
        headers=headers,
    )
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "processed"
    assert "password_hash" not in created.text
    assert body["original_name"] == "memoria.pdf"
    again = await client.post(
        "/api/v1/documents",
        data={"project_id": PROJECT},
        files={"upload": ("memoria.pdf", payload, "application/pdf")},
        headers=headers,
    )
    assert again.status_code == 201
    assert again.json()["revision"] == 2
    assert again.json()["sha256"] == body["sha256"]
    hidden = await client.get(f"/api/v1/documents/{body['id']}", headers=_token(private, OTHER))
    assert hidden.status_code == 404
    rejected = await client.post(
        "/api/v1/documents",
        data={"project_id": PROJECT},
        files={
            "upload": (
                "nota.pdf",
                b"%PDF-1.4\nX5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*",
                "application/pdf",
            )
        },
        headers=headers,
    )
    assert rejected.status_code == 422
    forbidden = await client.post(
        "/api/v1/documents",
        data={"project_id": PROJECT},
        files={"upload": ("memoria.pdf", payload, "application/pdf")},
        headers=_token(private, TENANT, role="viewer"),
    )
    assert forbidden.status_code == 403


async def test_missing_token_is_401(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/documents")
    assert response.status_code == 401
