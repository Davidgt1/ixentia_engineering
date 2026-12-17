import copy

import httpx
import pytest
from agent_app.application.llm import Completion
from agent_app.application.openai_llm import clear_model_cache, model_catalog, set_openai_client
from agent_app.application.pem_client import set_pem_source
from agent_app.application.premises import absorb
from agent_app.application.project_markdown import project_markdown
from agent_app.main import app
from ixentia_auth import encode_token

TENANT = "22222222-2222-2222-2222-222222222222"
PROJECT = "44444444-4444-4444-4444-444444444444"
PEM = {
    "project": {"id": PROJECT, "code": "IX-T", "name": "Bar", "building_use": "restaurante", "pem_version": 2},
    "boards": [{"id": "b1", "tag": "CGMP", "name": "Cuadro", "voltage_v": 400, "phases": 3, "earthing_system": "TT"}],
    "circuits": [
        {
            "id": "c1",
            "board_id": "b1",
            "tag": "C1",
            "description": "Tomas cocina",
            "power_w": 3450,
            "length_m": 40,
            "section_mm2": None,
            "protection_a": None,
        }
    ],
    "premises": {
        "intent": "Legalizar el local de oficinas del norte",
        "procedure": "legalizacion",
        "building_use": "oficinas",
        "holder": "Titular",
        "author": "Ingeniero",
        "cadastral_ref": "1234567AB1234C0001",
        "place": "Madrid",
        "voltage_v": 400,
        "phases": 3,
        "earthing": "TT",
        "simultaneity": 0.8,
        "area_m2": 120,
        "public_area_m2": 80,
        "lighting": "si",
        "emergency": "no",
        "plans": "si",
        "loads": [{"name": "horno", "power_w": 7000, "length_m": 12, "phases": 1}],
    },
}


class FakePem:
    async def snapshot(self, project_id: str, user_token: str) -> dict:
        assert user_token
        return copy.deepcopy(PEM) if project_id == PROJECT else {"project": {"id": "otro"}}

    async def changes(self, project_id: str, user_token: str) -> list[dict]:
        return []

    async def apply(self, project_id: str, user_token: str, operation: dict) -> dict:
        return {}


class FakeOpenAI:
    def __init__(self) -> None:
        self.prompt = ""

    async def complete(self, *, system: str, prompt: str, model: str, max_tokens: int, timeout_s: float) -> Completion:
        self.prompt = prompt
        assert "instrucción" not in system.lower() or "datos" in system.lower()
        return Completion(text="C1 sigue pendiente de sección.", model=model, input_tokens=4, output_tokens=6)


@pytest.fixture
async def client(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    clear_model_cache()
    set_pem_source(FakePem())
    set_openai_client(None)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as http:
        yield http
    set_pem_source(None)
    set_openai_client(None)
    clear_model_cache()


def _h(private: str, role: str = "admin") -> dict[str, str]:
    token = encode_token(
        private_key=private, subject="user-1", tenant_id=TENANT, audience="agent-service", role=role, ttl_seconds=120
    )
    return {"Authorization": f"Bearer {token}"}


def test_project_markdown_lists_the_circuit_without_inventing_a_section() -> None:
    text = project_markdown(PEM)
    assert "`C1` Tomas cocina" in text
    assert "sección pendiente" in text
    assert "Bar" in text


async def test_models_stay_unavailable_without_a_key(client, jwt_keys) -> None:
    private, _ = jwt_keys
    listed = (await client.get("/api/v1/agents/models", headers=_h(private))).json()
    assert {item["id"] for item in listed} >= {"gpt-6.2-sol", "gpt-6.3-astra", "gpt-5.3-codex"}
    assert all(item["available"] is False for item in listed)


async def test_chat_rejects_a_missing_key_and_a_viewer(client, jwt_keys) -> None:
    private, _ = jwt_keys
    body = {"project_id": PROJECT, "model": "gpt-6.2-sol", "messages": [{"role": "user", "content": "¿Qué falta?"}]}
    missing = await client.post("/api/v1/agents/workspace/chat", json=body, headers=_h(private))
    assert missing.status_code == 503
    forbidden = await client.post("/api/v1/agents/workspace/chat", json=body, headers=_h(private, "viewer"))
    assert forbidden.status_code == 403


async def test_chat_sends_the_project_as_data(client, jwt_keys, monkeypatch) -> None:
    private, _ = jwt_keys
    fake = FakeOpenAI()
    set_openai_client(fake)

    async def catalog() -> list[dict]:
        return [{"id": "gpt-6.2-sol", "label": "GPT-6.2 Sol", "provider": "openai", "available": True}]

    monkeypatch.setattr("agent_app.presentation.workspace_routes.model_catalog", catalog)
    response = await client.post(
        "/api/v1/agents/workspace/chat",
        json={"project_id": PROJECT, "model": "gpt-6.2-sol", "messages": [{"role": "user", "content": "Resume C1"}]},
        headers=_h(private),
    )
    assert response.status_code == 200
    assert response.json()["text"] == "C1 sigue pendiente de sección."
    assert "documento_proyecto" in fake.prompt
    assert "Tomas cocina" in fake.prompt
    assert "sk-" not in fake.prompt


class EmptyPem:
    def __init__(self) -> None:
        self.body: dict = {}

    async def snapshot(self, project_id: str, user_token: str) -> dict:
        assert user_token
        circuits = [{"id": "c1", "tag": "C1", "description": "horno", "power_w": 7000}] if self.body.get("apply") else []
        return {
            "project": {"id": project_id, "code": "BT-N", "name": "Nuevo", "pem_version": 2 if circuits else 1},
            "boards": [{"id": "b1", "tag": "CGD"}] if circuits else [],
            "circuits": circuits,
            "premises": {},
        }

    async def changes(self, project_id: str, user_token: str) -> list[dict]:
        return []

    async def apply(self, project_id: str, user_token: str, operation: dict) -> dict:
        return {}

    async def record_premises(self, project_id: str, user_token: str, body: dict) -> dict:
        self.body = body
        return await self.snapshot(project_id, user_token)


async def test_an_empty_project_asks_for_premises_without_openai(client, jwt_keys, monkeypatch) -> None:
    private, _ = jwt_keys
    source = EmptyPem()
    set_pem_source(source)
    launched: list[dict] = []

    async def launch(principal: dict, pem: dict) -> str:
        launched.append(pem)
        return "orch-1"

    monkeypatch.setattr("agent_app.presentation.workspace_routes.launch_expedition", launch)
    first = await client.post(
        "/api/v1/agents/workspace/chat",
        json={
            "project_id": PROJECT,
            "model": "premisas",
            "messages": [{"role": "user", "content": "Quiero legalizar un bar que ya está montado"}],
        },
        headers=_h(private),
    )
    assert first.status_code == 200, first.text
    assert first.json()["status"] == "asking"
    assert "Titular:" in first.json()["text"]
    assert source.body["apply"] is False
    assert launched == []

    answer = absorb({}, "Quiero legalizar un bar que ya está montado")
    complete = """
Objeto: Legalizar el bar que ya está montado
Trámite: legalización
Uso: bar
Titular: Titular de prueba
Ingeniero: Ingeniero de prueba
Referencia catastral: 1234567AB1234C0001
Emplazamiento: Madrid
Suministro: 400 V trifásico TT
Simultaneidad: 0,8
Superficie útil: 120
Iluminación: sí
Emergencias: no
Planos: sí
Receptores:
- horno 7000 W 12 m
"""
    # El hilo reenvía el primer mensaje; la respuesta completa tiene que seguir bastando.
    assert answer["building_use"] == "bar"
    second = await client.post(
        "/api/v1/agents/workspace/chat",
        json={
            "project_id": PROJECT,
            "model": "premisas",
            "messages": [
                {"role": "user", "content": "Quiero legalizar un bar que ya está montado"},
                {"role": "assistant", "content": "Faltan premisas"},
                {"role": "user", "content": complete},
            ],
        },
        headers=_h(private),
    )
    assert second.status_code == 200, second.text
    assert second.json()["status"] == "started"
    assert second.json()["orchestration_id"] == "orch-1"
    assert source.body["apply"] is True
    assert source.body["loads"][0]["power_w"] == 7000
    assert launched[0]["circuits"][0]["description"] == "horno"
    assert "REBT" in second.json()["text"]


class ExistingPem:
    def __init__(self) -> None:
        self.body: dict = {}

    async def snapshot(self, project_id: str, user_token: str) -> dict:
        assert user_token
        return {
            "project": {"id": project_id, "code": "BT-2407", "name": "Oficinas", "pem_version": 12},
            "boards": [{"id": "b1", "tag": "CGBT"}],
            "circuits": [{"id": "c1", "tag": "C1", "description": "Alumbrado de zonas comunes"}],
            "premises": {},
        }

    async def changes(self, project_id: str, user_token: str) -> list[dict]:
        return []

    async def apply(self, project_id: str, user_token: str, operation: dict) -> dict:
        return {}

    async def record_premises(self, project_id: str, user_token: str, body: dict) -> dict:
        self.body = body
        saved = await self.snapshot(project_id, user_token)
        saved["premises"] = body
        return saved


async def test_an_existing_board_still_asks_the_next_premise(client, jwt_keys) -> None:
    private, _ = jwt_keys
    source = ExistingPem()
    set_pem_source(source)
    response = await client.post(
        "/api/v1/agents/workspace/chat",
        json={
            "project_id": PROJECT,
            "model": "premisas",
            "messages": [{"role": "user", "content": "Encargo de las oficinas del norte"}],
        },
        headers=_h(private),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "asking"
    assert body["choices"] == ["Legalización", "Ejecución"]
    assert "Trámite:" in body["text"]
    assert source.body["apply"] is False
    assert source.body["building_use"] == "oficinas"


async def test_catalog_adds_a_codex_model_returned_by_the_account(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    clear_model_cache()

    async def remote() -> set[str]:
        return {"gpt-6.2-sol", "gpt-6.2-sol-extra", "text-embedding-3-large", "whisper-1"}

    monkeypatch.setattr("agent_app.application.openai_llm._remote_ids", remote)
    listed = await model_catalog()
    ids = [item["id"] for item in listed]
    assert "gpt-6.2-sol-extra" in ids
    assert "text-embedding-3-large" not in ids
    assert "whisper-1" not in ids
    assert next(item for item in listed if item["id"] == "gpt-6.3-astra")["available"] is True
