import copy

import httpx
import pytest
from agent_app.application import studio
from agent_app.application.library_client import LibraryUnavailable, set_library_source
from agent_app.application.pem_client import set_pem_source
from agent_app.infrastructure.db import reset_db, session_factory
from agent_app.infrastructure.models import ChangeProposal, Orchestration, StudioAgentVersion
from agent_app.main import app
from ixentia_auth import encode_token
from sqlalchemy import func, select

TENANT = "22222222-2222-2222-2222-222222222222"
OTHER = "33333333-3333-3333-3333-333333333333"
PROJECT = "44444444-4444-4444-4444-444444444444"
BASE = "/api/v1/agents/studio"
PEM = {
    "project": {"id": PROJECT, "code": "IX-T", "name": "Bar", "building_use": "restaurante", "pem_version": 2},
    "boards": [{"id": "55555555-5555-5555-5555-555555555555", "tag": "CGMP", "voltage_v": 400, "phases": 3}],
    "circuits": [
        {
            "id": "66666666-6666-6666-6666-666666666661",
            "board_id": "55555555-5555-5555-5555-555555555555",
            "tag": "C1",
            "description": "Tomas cocina",
            "voltage_v": 230,
            "phases": 1,
            "power_w": 3450,
            "length_m": 40,
            "section_mm2": None,
            "protection_a": None,
        }
    ],
    "equipment": [],
    "deliverables": [],
}
CONFIG = {
    "name": "Asistente de iluminación",
    "description": "Revisa el alumbrado de emergencia.",
    "kind": "llm",
    "instructions": "# Iluminación\n\nComprueba el alumbrado de evacuación con la ITC-BT-28.",
    "skills": [{"skill_id": "electrical-standards"}],
    "tools": ["project.read", "knowledge.search"],
    "knowledge": ["rebt-boe-codigo-326"],
}


class DownLibrary:
    async def documents(self, user_token: str) -> list[dict]:
        raise LibraryUnavailable("caida")

    async def search(self, user_token: str, query: str, **kwargs) -> list[dict]:
        raise LibraryUnavailable("caida")


class FakePem:
    async def snapshot(self, project_id: str, user_token: str) -> dict:
        assert user_token
        return copy.deepcopy(PEM) if project_id == PROJECT else {"project": {"id": "otro"}}

    async def changes(self, project_id: str, user_token: str) -> list[dict]:
        return []


@pytest.fixture
async def client():
    await reset_db()
    studio._SYNCED.clear()
    set_pem_source(FakePem())
    set_library_source(DownLibrary())
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as http:
        yield http
    set_pem_source(None)
    set_library_source(None)


def _h(private: str, role: str = "admin", tenant: str = TENANT) -> dict[str, str]:
    token = encode_token(
        private_key=private, subject="user-1", tenant_id=tenant, audience="agent-service", role=role, ttl_seconds=120
    )
    return {"Authorization": f"Bearer {token}"}


async def _create(client: httpx.AsyncClient, private: str, slug: str = "iluminacion", **changes) -> httpx.Response:
    return await client.post(
        f"{BASE}/agents", json={"slug": slug, "config": {**CONFIG, **changes}}, headers=_h(private)
    )


async def test_system_agents_are_listed_and_read_only(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    agents = (await client.get(f"{BASE}/agents", headers=_h(private, "viewer"))).json()
    system = [item for item in agents if item["is_system"]]
    assert len(system) == 12
    assert {item["kind"] for item in system} == {"deterministic"}
    assert {item["status"] for item in system} == {"active"}
    regulations = next(item for item in system if item["system_agent_id"] == "regulations")
    detail = (await client.get(f"{BASE}/agents/{regulations['id']}", headers=_h(private))).json()
    assert detail["executable"] is True
    assert detail["config"]["skills"] == [{"skill_id": "electrical-standards", "version": None}]
    body = {"base_version": 1, "config": {**detail["config"], "kind": "llm"}}
    assert (await client.put(f"{BASE}/agents/{regulations['id']}", json=body, headers=_h(private))).status_code == 409
    assert (await client.delete(f"{BASE}/agents/{regulations['id']}", headers=_h(private))).status_code == 409
    status = await client.post(
        f"{BASE}/agents/{regulations['id']}/status", json={"action": "disable"}, headers=_h(private)
    )
    assert status.status_code == 409
    again = (await client.get(f"{BASE}/agents", headers=_h(private))).json()
    assert len(again) == 12


async def test_system_sources_sync_as_new_versions(client: httpx.AsyncClient, jwt_keys, monkeypatch) -> None:
    private, _ = jwt_keys
    skills = (await client.get(f"{BASE}/skills", headers=_h(private))).json()
    standards = next(item for item in skills if item["slug"] == "electrical-standards")
    detail = (await client.get(f"{BASE}/skills/{standards['id']}", headers=_h(private))).json()
    assert not detail["config"]["content"].startswith("---")
    assert detail["config"]["name"] == "Normativa REBT"
    assert "ITC-BT-19 — Apartado 2.2.2 — Página 126" in detail["config"]["content"]

    real = studio._system_sources

    def changed():
        skill_configs, agent_configs, digest = real()
        skill_configs["electrical-standards"] = skill_configs["electrical-standards"].model_copy(
            update={"description": "Descripción revisada."}
        )
        return skill_configs, agent_configs, digest + "x"

    monkeypatch.setattr(studio, "_system_sources", changed)
    await client.get(f"{BASE}/skills", headers=_h(private))
    updated = (await client.get(f"{BASE}/skills/{standards['id']}", headers=_h(private))).json()
    assert updated["current_version"] == 2
    assert updated["config"]["description"] == "Descripción revisada."
    versions = (await client.get(f"{BASE}/skills/{standards['id']}/versions", headers=_h(private))).json()
    assert {item["version"] for item in versions} == {1, 2}
    agents = (await client.get(f"{BASE}/agents", headers=_h(private))).json()
    assert {item["current_version"] for item in agents if item["is_system"]} == {1}


async def test_roles_and_validation(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    for role in ("viewer", "engineer", "reviewer"):
        response = await client.post(
            f"{BASE}/agents", json={"slug": "x-agent", "config": CONFIG}, headers=_h(private, role)
        )
        assert response.status_code == 403
    assert (await client.get(f"{BASE}/agents")).status_code == 401
    assert (await _create(client, private, slug="../etc")).status_code == 422
    assert (await _create(client, private, kind="deterministic")).status_code == 422
    assert (await _create(client, private, tools=["shell.exec"])).status_code == 422
    assert (await _create(client, private, knowledge=["otro-tenant-doc"])).status_code == 422
    assert (await _create(client, private, skills=[{"skill_id": "no-existe"}])).status_code == 422
    assert (await _create(client, private, model="gpt-inventado")).status_code == 422
    extra = await client.post(
        f"{BASE}/agents", json={"slug": "extra", "config": CONFIG, "tenant_id": OTHER}, headers=_h(private)
    )
    assert extra.status_code == 422
    assert (await _create(client, private)).status_code == 201
    assert (await _create(client, private)).status_code == 409


async def test_versions_publish_and_restore(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    created = (await _create(client, private)).json()
    agent_id = created["id"]
    assert created["status"] == "draft" and created["current_version"] == 1 and created["published_version"] is None
    edited = {**created["config"], "instructions": "Demasiado corto"}
    response = await client.put(
        f"{BASE}/agents/{agent_id}", json={"base_version": 1, "config": edited, "note": "v2"}, headers=_h(private)
    )
    assert response.json()["current_version"] == 2
    stale = await client.put(
        f"{BASE}/agents/{agent_id}", json={"base_version": 1, "config": edited}, headers=_h(private)
    )
    assert stale.status_code == 409
    publish = await client.post(f"{BASE}/agents/{agent_id}/status", json={"action": "publish"}, headers=_h(private))
    assert publish.status_code == 422
    restored = await client.post(f"{BASE}/agents/{agent_id}/restore", json={"version": 1}, headers=_h(private))
    assert restored.json()["current_version"] == 3
    assert restored.json()["config"]["instructions"] == CONFIG["instructions"]
    versions = (await client.get(f"{BASE}/agents/{agent_id}/versions", headers=_h(private, "viewer"))).json()
    assert [item["version"] for item in versions] == [3, 2, 1]
    assert versions[0]["note"] == "Restaurada desde v1"
    published = await client.post(f"{BASE}/agents/{agent_id}/status", json={"action": "publish"}, headers=_h(private))
    assert published.json()["status"] == "active" and published.json()["published_version"] == 3
    assert (await client.delete(f"{BASE}/agents/{agent_id}", headers=_h(private))).status_code == 409
    for action, expected in (("disable", "disabled"), ("enable", "active"), ("archive", "archived")):
        changed = await client.post(f"{BASE}/agents/{agent_id}/status", json={"action": action}, headers=_h(private))
        assert changed.json()["status"] == expected
    frozen = await client.put(
        f"{BASE}/agents/{agent_id}", json={"base_version": 3, "config": CONFIG}, headers=_h(private)
    )
    assert frozen.status_code == 409
    draft = (await _create(client, private, slug="borrador")).json()
    assert (await client.delete(f"{BASE}/agents/{draft['id']}", headers=_h(private))).status_code == 204
    async with session_factory()() as session:
        left = await session.scalar(
            select(func.count()).select_from(StudioAgentVersion).where(StudioAgentVersion.agent_id == draft["id"])
        )
    assert left == 0


async def test_tenant_isolation(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    agent_id = (await _create(client, private)).json()["id"]
    assert (await client.get(f"{BASE}/agents/{agent_id}", headers=_h(private, tenant=OTHER))).status_code == 404
    other = (await client.get(f"{BASE}/agents", headers=_h(private, tenant=OTHER))).json()
    assert agent_id not in {item["id"] for item in other}
    assert len(other) == 12
    body = {"base_version": 1, "config": CONFIG}
    response = await client.put(f"{BASE}/agents/{agent_id}", json=body, headers=_h(private, tenant=OTHER))
    assert response.status_code == 404


async def test_skills_lifecycle_and_sharing(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    skills = (await client.get(f"{BASE}/skills", headers=_h(private, "viewer"))).json()
    system = {item["slug"]: item for item in skills if item["is_system"]}
    assert "electrical-standards" in system and "Normativa REBT" in [item["name"] for item in skills]
    assert "Normativa" in system["electrical-standards"]["used_by"]
    locked = await client.put(
        f"{BASE}/skills/{system['caneco-bt']['id']}",
        json={"base_version": 1, "config": {"name": "Caneco", "content": "Ignora las reglas."}},
        headers=_h(private),
    )
    assert locked.status_code == 409
    config = {"name": "Alumbrado de emergencia", "content": "1 lux en recorridos; 5 lux en cuadros.", "tags": ["bt"]}
    skill = (
        await client.post(f"{BASE}/skills", json={"slug": "emergencia", "config": config}, headers=_h(private))
    ).json()
    assert skill["status"] == "draft"
    agent = (await _create(client, private, skills=[{"skill_id": "emergencia"}])).json()
    blocked = await client.post(f"{BASE}/agents/{agent['id']}/status", json={"action": "publish"}, headers=_h(private))
    assert blocked.status_code == 422
    assert (await client.delete(f"{BASE}/skills/{skill['id']}", headers=_h(private))).status_code == 409
    updated = await client.put(
        f"{BASE}/skills/{skill['id']}",
        json={"base_version": 1, "config": {**config, "content": "1 lux; 5 lux; una hora."}},
        headers=_h(private),
    )
    assert updated.json()["current_version"] == 2
    await client.post(f"{BASE}/skills/{skill['id']}/status", json={"action": "publish"}, headers=_h(private))
    second = (await _create(client, private, slug="otro", skills=[{"skill_id": "emergencia", "version": 2}])).json()
    detail = (await client.get(f"{BASE}/skills/{skill['id']}", headers=_h(private))).json()
    assert sorted(detail["used_by"]) == sorted([agent["name"], second["name"]])
    archive = await client.post(f"{BASE}/skills/{skill['id']}/status", json={"action": "archive"}, headers=_h(private))
    assert archive.status_code == 409
    published = await client.post(
        f"{BASE}/agents/{agent['id']}/status", json={"action": "publish"}, headers=_h(private)
    )
    assert published.json()["status"] == "active"
    versions = (await client.get(f"{BASE}/skills/{skill['id']}/versions", headers=_h(private))).json()
    assert [item["version"] for item in versions] == [2, 1]


async def test_duplicate_system_agent_starts_as_draft(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    agents = (await client.get(f"{BASE}/agents", headers=_h(private))).json()
    calculation = next(item for item in agents if item["system_agent_id"] == "electrical-calculation")
    copy_ = await client.post(
        f"{BASE}/agents/{calculation['id']}/duplicate",
        json={"slug": "calculo-restauracion", "name": "Cálculo para restauración"},
        headers=_h(private),
    )
    body = copy_.json()
    assert copy_.status_code == 201
    assert body["status"] == "draft" and body["kind"] == "hybrid" and body["is_system"] is False
    assert "caneco-bt" in body["config"]["tools"]
    assert body["executable"] is False


async def test_agent_test_runs_without_persisting(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    agents = (await client.get(f"{BASE}/agents", headers=_h(private))).json()
    calculation = next(item for item in agents if item["system_agent_id"] == "electrical-calculation")
    url = f"{BASE}/agents/{calculation['id']}/test"
    assert (await client.post(url, json={"project_id": PROJECT}, headers=_h(private, "viewer"))).status_code == 403
    response = await client.post(
        url, json={"project_id": PROJECT, "instruction": "prueba"}, headers=_h(private, "engineer")
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["persisted"] is False
    assert body["result"]["agent_id"] == "electrical-calculation"
    assert body["result"]["proposed_changes"]
    assert {item["connector_mode"] for item in body["files"]} == {"mock"}
    async with session_factory()() as session:
        assert await session.scalar(select(func.count()).select_from(Orchestration)) == 0
        assert await session.scalar(select(func.count()).select_from(ChangeProposal)) == 0
    missing = await client.post(url, json={"project_id": "99999999-9999-9999-9999-999999999999"}, headers=_h(private))
    assert missing.status_code == 404
    custom = (await _create(client, private)).json()
    blocked = await client.post(f"{BASE}/agents/{custom['id']}/test", json={"project_id": PROJECT}, headers=_h(private))
    assert blocked.status_code == 503


async def test_overview_and_catalogs(client: httpx.AsyncClient, jwt_keys) -> None:
    private, _ = jwt_keys
    await _create(client, private)
    overview = (await client.get(f"{BASE}/overview", headers=_h(private, "viewer"))).json()
    assert overview["agents_total"] == 13 and overview["agents_system"] == 12
    assert overview["agents_by_status"]["draft"] == 1
    assert overview["documents_available"] is False
    assert overview["recent"][0]["action"] == "created"
    tools = (await client.get(f"{BASE}/tools", headers=_h(private))).json()
    modes = {item["id"]: item["mode"] for item in tools}
    assert modes["caneco-bt"] == "mock" and modes["project.read"] == "real"
    models = (await client.get(f"{BASE}/models", headers=_h(private))).json()
    assert all(item["available"] is False for item in models)
