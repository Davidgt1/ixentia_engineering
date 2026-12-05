"""Recorrido de los 18 pasos del proyecto BT demo por las mismas rutas que publica Nginx."""

import io
import os

import httpx
import pytest
from agent_app.infrastructure.db import reset_db as reset_agents
from agent_app.main import app as agent_app
from audit_app.application.consume import consume_event
from audit_app.infrastructure.db import reset_db as reset_audit
from audit_app.infrastructure.db import session_factory as audit_sessions
from audit_app.main import app as audit_app
from budget_app.infrastructure.store import reset_db as reset_budget
from budget_app.main import app as budget_app
from document_app.infrastructure.db import reset_db as reset_documents
from document_app.main import app as document_app
from engineering_app.infrastructure.store import reset_db as reset_engineering
from engineering_app.main import app as engineering_app
from identity_app.application.service import bootstrap_admin
from identity_app.infrastructure.db import reset_db as reset_identity
from identity_app.infrastructure.db import session_factory as identity_sessions
from identity_app.main import app as identity_app
from integration_app.main import app as integration_app
from ixentia_auth import encode_token
from notification_app.infrastructure.store import reset_db as reset_notifications
from notification_app.main import app as notification_app
from project_app.infrastructure.db import reset_db as reset_projects
from project_app.main import app as project_app
from pypdf import PdfWriter
from quality_app.infrastructure.store import reset_db as reset_quality
from quality_app.main import app as quality_app

BC3 = "~V|Ixentia|FIEBDC-3/2020|demo|\n~D|CAP01\\PART01|ud|Punto de luz ficticio|10|12.50|2026|0|\n"


def _pdf() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


async def _client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://testserver")


@pytest.fixture
async def flow():
    os.environ["BOOTSTRAP_ADMIN_EMAIL"] = "admin@example.com"
    os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "ValidPassw0rd!"
    os.environ["BOOTSTRAP_ORG_NAME"] = "Ixentia Demo"
    await reset_identity()
    async with identity_sessions()() as session:
        await bootstrap_admin(session)
    for reset in (
        reset_projects,
        reset_documents,
        reset_engineering,
        reset_quality,
        reset_budget,
        reset_agents,
        reset_audit,
        reset_notifications,
    ):
        await reset()
    clients = {
        "identity": await _client(identity_app),
        "project": await _client(project_app),
        "document": await _client(document_app),
        "engineering": await _client(engineering_app),
        "integration": await _client(integration_app),
        "budget": await _client(budget_app),
        "quality": await _client(quality_app),
        "agent": await _client(agent_app),
        "audit": await _client(audit_app),
        "notification": await _client(notification_app),
    }
    try:
        yield clients
    finally:
        for client in clients.values():
            await client.aclose()


async def test_bt_demo_eighteen_steps(flow, jwt_keys: tuple[str, str]) -> None:
    private, _public = jwt_keys
    identity = flow["identity"]
    login = await identity.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "ValidPassw0rd!"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {identity.cookies.get('access_token')}"}

    project = await flow["project"].post(
        "/api/v1/projects", json={"code": "BT-DEMO", "name": "Cuadro demo"}, headers=headers
    )
    assert project.status_code == 201
    project_id = project.json()["id"]

    uploaded = await flow["document"].post(
        "/api/v1/documents",
        data={"project_id": project_id},
        files={"upload": ("memoria.pdf", _pdf(), "application/pdf")},
        headers=headers,
    )
    assert uploaded.status_code == 201
    assert uploaded.json()["status"] == "processed"

    requirements_agent = await flow["agent"].post(
        "/api/v1/agents/runs",
        json={"agent_id": "requirements-engineer", "prompt": "extrae requisitos del pliego ficticio"},
        headers=headers,
    )
    assert requirements_agent.status_code == 201
    assert requirements_agent.json()["output"]["approval_required"] is True

    board = await flow["project"].post(
        f"/api/v1/projects/{project_id}/boards",
        json={"tag": "CGP", "name": "General", "voltage_v": 400, "phases": 3},
        headers=headers,
    )
    assert board.status_code == 201

    calculation = await flow["engineering"].post(
        "/api/v1/calculations",
        json={"project_id": project_id, "power_w": 0, "length_m": 10, "voltage_v": 230},
        headers=headers,
    )
    assert calculation.status_code == 201
    assert calculation.json()["is_engineering_validated"] is False

    caneco = await flow["integration"].post(
        "/api/v1/integrations/caneco/jobs", json={"project_code": "BT-DEMO"}, headers=headers
    )
    assert caneco.status_code == 201
    assert caneco.json()["electrically_valid"] is False

    drawing = await flow["engineering"].post(
        "/api/v1/drawings",
        json={"project_id": project_id, "drawing_number": "EL-001", "layers": ["UNIFILAR"]},
        headers=headers,
    )
    assert drawing.status_code == 201
    zwcad = await flow["integration"].post(
        "/api/v1/integrations/zwcad/drawings", json={"project_code": "EL-001"}, headers=headers
    )
    assert zwcad.json()["electrically_valid"] is False

    budget = await flow["budget"].post(
        "/api/v1/budgets/import/bc3", json={"project_id": project_id, "content": BC3}, headers=headers
    )
    assert budget.json()["total"] == 125.0
    menfis = await flow["integration"].post(
        "/api/v1/integrations/menfis/budgets", json={"content": BC3}, headers=headers
    )
    assert menfis.json()["full_validation"] is False

    qa = await flow["agent"].post(
        "/api/v1/agents/runs",
        json={"agent_id": "technical-qa", "prompt": "cruza requisitos y presupuesto"},
        headers=headers,
    )
    assert qa.status_code == 201

    requirement = await flow["quality"].post(
        "/api/v1/requirements",
        json={"project_id": project_id, "code": "R1", "description": "Alumbrado ficticio"},
        headers=headers,
    )
    assert requirement.status_code == 201
    issue = await flow["quality"].post(
        "/api/v1/issues",
        json={"project_id": project_id, "description": "Falta longitud", "severity": "medium"},
        headers=headers,
    )
    assert issue.status_code == 201
    change = await flow["quality"].post(
        "/api/v1/changes",
        json={
            "project_id": project_id,
            "description": "Revision de plano",
            "old_revision": "A",
            "new_revision": "B",
        },
        headers=headers,
    )
    assert change.json()["impact_level"] == "high"

    reviewer = encode_token(
        private_key=private,
        subject=login.json()["id"],
        tenant_id=login.json()["tenant_id"],
        audience="quality-service",
        role="reviewer",
        ttl_seconds=120,
    )
    approval = await flow["quality"].post(
        "/api/v1/approvals",
        json={"requirement_id": requirement.json()["id"], "decision": "approved"},
        headers={"Authorization": f"Bearer {reviewer}"},
    )
    assert approval.status_code == 201

    envelope = {
        "event_id": "55555555-5555-5555-5555-555555555555",
        "event_type": "audit.action.recorded",
        "event_version": 1,
        "occurred_at": "2026-12-05T12:00:00Z",
        "tenant_id": login.json()["tenant_id"],
        "actor_id": login.json()["id"],
        "correlation_id": "66666666-6666-6666-6666-666666666666",
        "producer": "quality-service",
        "payload": {"action": "approval.recorded"},
    }
    async with audit_sessions()() as session:
        assert await consume_event(session, envelope) is True
    notice = await flow["notification"].post(
        "/api/v1/notifications", json={"message": "Requisito aprobado"}, headers=headers
    )
    assert notice.status_code == 201
    dashboard = await flow["quality"].get("/api/v1/quality/dashboard", headers=headers)
    assert dashboard.status_code == 200
    assert dashboard.json()["requirements"] == 1
