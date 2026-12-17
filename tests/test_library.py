import json

import httpx
import pymupdf
import pytest
from document_app.application import extract as ex
from document_app.application import library
from document_app.infrastructure.db import reset_db
from document_app.main import app
from ixentia_auth import encode_token

TENANT = "22222222-2222-2222-2222-222222222222"
OTHER = "33333333-3333-3333-3333-333333333333"
BASE = "/api/v1/documents/library"


def _h(private: str, role: str = "admin", tenant: str = TENANT) -> dict[str, str]:
    token = encode_token(
        private_key=private, subject="user-1", tenant_id=tenant, audience="document-service", role=role, ttl_seconds=120
    )
    return {"Authorization": f"Bearer {token}"}


def _pdf_with_table() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "1. OBJETO", fontsize=12)
    page.insert_text(
        (72, 96), "Este procedimiento fija el alumbrado de emergencia en locales comerciales.", fontsize=10
    )
    page.insert_text((72, 112), "La autonomía mínima del alumbrado de evacuación es de una hora.", fontsize=10)
    x0, y0, width, height = 72, 160, 150, 24
    for row in range(3):
        for col in range(2):
            page.draw_rect(
                pymupdf.Rect(x0 + col * width, y0 + row * height, x0 + (col + 1) * width, y0 + (row + 1) * height)
            )
    cells = [("Zona", "Lux"), ("Evacuación", "1"), ("Cuadros", "5")]
    for row, (left, right) in enumerate(cells):
        page.insert_text((x0 + 6, y0 + row * height + 16), left, fontsize=10)
        page.insert_text((x0 + width + 6, y0 + row * height + 16), right, fontsize=10)
    second = document.new_page()
    second.insert_text((72, 72), "2. CAÍDA DE TENSIÓN", fontsize=12)
    second.insert_text(
        (72, 96), "La caída de tensión en la derivación individual no supera el uno por ciento.", fontsize=10
    )
    data = document.tobytes()
    document.close()
    return data


def _pdf_image_only() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Texto de la primera página con contenido legible.", fontsize=10)
    scanned = document.new_page()
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40), False)
    pixmap.clear_with(200)
    scanned.insert_image(pymupdf.Rect(72, 72, 300, 300), pixmap=pixmap)
    data = document.tobytes()
    document.close()
    return data


@pytest.fixture
async def client():
    await reset_db()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as http:
        yield http
    await library.wait_idle()


async def _upload(
    client, private, name, content, title="Procedimiento de alumbrado", kind="technical_procedure", **extra
):
    data = {"title": title, "knowledge_type": kind, **extra}
    return await client.post(
        BASE, data=data, files={"file": (name, content, "application/octet-stream")}, headers=_h(private)
    )


async def _processed(client, private, document_id: str) -> dict:
    await library.wait_idle()
    return (await client.get(f"{BASE}/{document_id}", headers=_h(private))).json()


async def test_pdf_pipeline_sections_tables_and_cited_search(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    created = await _upload(client, private, "procedimiento.pdf", _pdf_with_table(), edition="Rev. 2")
    assert created.status_code == 202
    assert created.json()["status"] == "pending"
    document = await _processed(client, private, created.json()["id"])
    assert document["status"] == "processed"
    assert document["report"]["pages"] == 2
    assert document["report"]["tables"] == 1
    chunks = (await client.get(f"{BASE}/{document['id']}/chunks", headers=_h(private, "viewer"))).json()
    assert {item["kind"] for item in chunks} == {"text", "table"}
    assert any(item["section"] == "2. CAÍDA DE TENSIÓN" and item["page_start"] == 2 for item in chunks)
    hits = (
        await client.get(
            f"{BASE}/search", params={"q": "autonomía evacuación una hora"}, headers=_h(private, "engineer")
        )
    ).json()
    assert hits[0]["citation"] == "Fuente: Procedimiento de alumbrado — 1. OBJETO — Página 1"
    assert hits[0]["edition"] == "Rev. 2"
    assert (
        await client.get(f"{BASE}/search", params={"q": "autonomía evacuación"}, headers=_h(private, tenant=OTHER))
    ).json() == []
    assert (await client.get(f"{BASE}/{document['id']}", headers=_h(private, tenant=OTHER))).status_code == 404
    stats = (await client.get(f"{BASE}/stats", headers=_h(private))).json()
    assert stats["documents"] == 1 and stats["chunks"] == len(chunks)


async def test_text_formats_and_rejections(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    markdown = (
        "# Criterios\n\nSección mínima de 2,5 mm² en tomas.\n\n| Circuito | Sección |\n| --- | --- |\n| C2 | 2,5 |\n"
    )
    md = await _upload(
        client, private, "criterios.md", markdown.encode(), title="Criterios internos", kind="internal_standard"
    )
    payload = {"cables": {"H07V-K": {"seccion": 2.5, "iz": 21}}}
    js = await _upload(
        client, private, "cables.json", json.dumps(payload).encode(), title="Tabla de cables", kind="technical_table"
    )
    txt = await _upload(
        client, private, "nota.txt", "NOTA DE OBRA\nRevisar diferenciales de 30 mA.".encode(), title="Nota"
    )
    assert {md.status_code, js.status_code, txt.status_code} == {202}
    md_doc = await _processed(client, private, md.json()["id"])
    assert md_doc["status"] == "processed" and md_doc["report"]["tables"] == 1
    hit = (
        await client.get(
            f"{BASE}/search", params={"q": "H07V-K seccion", "knowledge_type": "technical_table"}, headers=_h(private)
        )
    ).json()
    assert hit and hit[0]["title"] == "Tabla de cables" and "cables.H07V-K.seccion: 2.5" in hit[0]["excerpt"]
    only = await client.get(
        f"{BASE}/search", params={"q": "diferenciales", "document_id": [md.json()["id"]]}, headers=_h(private)
    )
    assert only.json() == []
    rejected = [
        ("datos.json", b"{no es json"),
        ("../malo.txt", b"hola"),
        ("binario.txt", b"abc\x00def"),
        ("virus.txt", ex.EICAR),
        ("falso.pdf", b"hola"),
        ("programa.exe", b"MZ"),
        ("profundo.json", ("[" * 30 + "]" * 30).encode()),
    ]
    for name, content in rejected:
        assert (await _upload(client, private, name, content)).status_code == 422, name
    assert (await _upload(client, private, "otra.md", markdown.encode())).status_code == 409
    assert (await _upload(client, private, "x.md", b"# x", kind="otro")).status_code == 422
    assert (await _upload(client, private, "x.md", b"# x", title="ab")).status_code == 422


async def test_roles_partial_versions_archive_and_delete(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    for role in ("engineer", "reviewer", "viewer"):
        response = await client.post(
            BASE,
            data={"title": "Manual", "knowledge_type": "technical_procedure"},
            files={"file": ("m.txt", b"texto", "text/plain")},
            headers=_h(private, role),
        )
        assert response.status_code == 403
    assert (await client.get(BASE)).status_code == 401
    scanned = await _upload(
        client, private, "escaneado.pdf", _pdf_image_only(), title="Ficha escaneada", kind="manufacturer_specification"
    )
    doc = await _processed(client, private, scanned.json()["id"])
    assert doc["status"] == "partial"
    assert doc["report"]["image_only_pages"] == [2]
    assert "sin OCR" in doc["report"]["warnings"][0]

    first = await _upload(client, private, "v1.txt", "Versión uno del manual de montaje.".encode(), title="Manual")
    await library.wait_idle()
    second = await _upload(
        client,
        private,
        "v2.txt",
        "Versión dos del manual de montaje.".encode(),
        title="Manual",
        replaces_id=first.json()["id"],
    )
    assert second.json()["version"] == 2
    old = await _processed(client, private, first.json()["id"])
    assert old["status"] == "archived"
    hits = (await client.get(f"{BASE}/search", params={"q": "manual montaje"}, headers=_h(private))).json()
    assert [item["document_id"] for item in hits] == [second.json()["id"]]

    doc_id = second.json()["id"]
    assert (await client.post(f"{BASE}/{doc_id}/archive", headers=_h(private, "engineer"))).status_code == 403
    assert (await client.post(f"{BASE}/{doc_id}/archive", headers=_h(private))).json()["status"] == "archived"
    assert (await client.get(f"{BASE}/search", params={"q": "manual montaje"}, headers=_h(private))).json() == []
    assert (await client.post(f"{BASE}/{doc_id}/unarchive", headers=_h(private))).status_code == 202
    assert (await _processed(client, private, doc_id))["status"] == "processed"
    assert (await client.post(f"{BASE}/{doc_id}/reprocess", headers=_h(private))).status_code == 202
    assert (await _processed(client, private, doc_id))["status"] == "processed"
    assert (await client.delete(f"{BASE}/{doc_id}", headers=_h(private, tenant=OTHER))).status_code == 404
    assert (await client.delete(f"{BASE}/{doc_id}", headers=_h(private))).status_code == 204
    assert (await client.get(f"{BASE}/{doc_id}", headers=_h(private))).status_code == 404
    assert (await client.get(f"{BASE}/not-a-uuid", headers=_h(private))).status_code == 422


def test_chunking_keeps_sections_and_limits() -> None:
    extraction = ex.extract("md", ("# Uno\n\n" + "Frase larga de prueba. " * 200 + "\n\n## Dos\n\nFinal.").encode())
    chunks = ex.chunk(extraction)
    assert all(len(item.text) <= ex.CHUNK_CHARS for item in chunks)
    assert chunks[0].section == "Uno" and chunks[-1].section == "Dos"
    assert ex.excerpt("La caída de tensión máxima", "caida").startswith("La caída")
