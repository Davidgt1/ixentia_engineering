from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from ixentia_sdk.events import EventEnvelope
from ixentia_sdk.outbox import OutboxMessage
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from project_app.infrastructure.db import bind_tenant, get_session
from project_app.infrastructure.models import Board, Circuit, Deliverable, Equipment, Project

router = APIRouter()
WRITERS = {"admin", "engineer"}


class ProjectIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    project_type: str = Field(default="bt", max_length=40)
    country: str = Field(default="ES", max_length=80)
    region: str = Field(default="", max_length=80)


class ProjectOut(BaseModel):
    id: str
    code: str
    name: str
    project_type: str
    country: str
    region: str
    status: str
    revision: str


class BoardIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tag: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    voltage_v: int = Field(ge=1, le=100000)
    phases: int = Field(ge=1, le=3)
    earthing_system: str = Field(default="TT", max_length=16)


class BoardOut(BoardIn):
    id: str
    project_id: str


class CircuitIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    board_id: str = Field(min_length=36, max_length=36)
    tag: str = Field(min_length=1, max_length=64)
    description: str = Field(default="", max_length=300)
    voltage_v: int = Field(ge=1, le=100000)
    phases: int = Field(default=1, ge=1, le=3)
    power_w: int = Field(default=0, ge=0, le=10_000_000)
    length_m: int = Field(default=0, ge=0, le=100_000)


class CircuitOut(CircuitIn):
    id: str
    project_id: str


class EquipmentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tag: str = Field(min_length=1, max_length=64)
    asset_type: str = Field(min_length=1, max_length=40)
    manufacturer: str = Field(default="", max_length=120)
    model: str = Field(default="", max_length=120)


class EquipmentOut(EquipmentIn):
    id: str
    project_id: str


class DeliverableIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    discipline: str = Field(default="electrical", max_length=40)


class DeliverableOut(DeliverableIn):
    id: str
    project_id: str
    revision: str
    status: str


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


def _require_writer(principal: dict) -> None:
    if principal.get("role") not in WRITERS:
        raise HTTPException(status_code=403, detail="Prohibido")


async def _project(session: AsyncSession, tenant_id: str, project_id: str) -> Project:
    project = await session.scalar(select(Project).where(Project.id == project_id, Project.tenant_id == tenant_id))
    if project is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    return project


def _to_project(project: Project) -> ProjectOut:
    return ProjectOut(
        id=project.id,
        code=project.code,
        name=project.name,
        project_type=project.project_type,
        country=project.country,
        region=project.region,
        status=project.status,
        revision=project.revision,
    )


@router.get("/api/v1/projects", response_model=list[ProjectOut])
async def list_projects(request: Request, session: AsyncSession = Depends(get_session)) -> list[ProjectOut]:
    principal = _principal(request)
    await bind_tenant(session, str(principal["tenant_id"]))
    rows = (await session.scalars(select(Project).where(Project.tenant_id == principal["tenant_id"]))).all()
    return [_to_project(row) for row in rows]


@router.post("/api/v1/projects", response_model=ProjectOut, status_code=201)
async def create_project(body: ProjectIn, request: Request, session: AsyncSession = Depends(get_session)) -> ProjectOut:
    principal = _principal(request)
    _require_writer(principal)
    await bind_tenant(session, str(principal["tenant_id"]))
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    project = Project(
        id=str(uuid4()),
        tenant_id=str(principal["tenant_id"]),
        code=body.code,
        name=body.name,
        project_type=body.project_type,
        country=body.country,
        region=body.region,
        status="draft",
        revision="A",
        created_at=now,
        updated_at=now,
    )
    envelope = EventEnvelope(
        event_id=uuid4(),
        event_type="audit.action.recorded",
        event_version=1,
        occurred_at=now,
        tenant_id=principal["tenant_id"],
        actor_id=str(principal["sub"]),
        correlation_id=uuid4(),
        producer="project-service",
        payload={"action": "project.created", "project_id": project.id},
    )
    session.add(project)
    session.add(
        OutboxMessage(
            id=str(envelope.event_id),
            event_type=envelope.event_type,
            body=envelope.model_dump(mode="json"),
            created_at=now,
            published_at=None,
        )
    )
    await session.commit()
    return _to_project(project)


@router.get("/api/v1/projects/{project_id}", response_model=ProjectOut)
async def get_project(project_id: str, request: Request, session: AsyncSession = Depends(get_session)) -> ProjectOut:
    principal = _principal(request)
    await bind_tenant(session, str(principal["tenant_id"]))
    return _to_project(await _project(session, str(principal["tenant_id"]), project_id))


@router.post("/api/v1/projects/{project_id}/boards", response_model=BoardOut, status_code=201)
async def create_board(
    project_id: str, body: BoardIn, request: Request, session: AsyncSession = Depends(get_session)
) -> BoardOut:
    principal = _principal(request)
    _require_writer(principal)
    await bind_tenant(session, str(principal["tenant_id"]))
    await _project(session, str(principal["tenant_id"]), project_id)
    board = Board(id=str(uuid4()), tenant_id=str(principal["tenant_id"]), project_id=project_id, **body.model_dump())
    session.add(board)
    await session.commit()
    return BoardOut(id=board.id, project_id=project_id, **body.model_dump())


@router.get("/api/v1/projects/{project_id}/boards", response_model=list[BoardOut])
async def list_boards(
    project_id: str, request: Request, session: AsyncSession = Depends(get_session)
) -> list[BoardOut]:
    principal = _principal(request)
    await bind_tenant(session, str(principal["tenant_id"]))
    await _project(session, str(principal["tenant_id"]), project_id)
    rows = (
        await session.scalars(
            select(Board).where(Board.project_id == project_id, Board.tenant_id == principal["tenant_id"])
        )
    ).all()
    return [
        BoardOut(
            id=row.id,
            project_id=row.project_id,
            tag=row.tag,
            name=row.name,
            voltage_v=row.voltage_v,
            phases=row.phases,
            earthing_system=row.earthing_system,
        )
        for row in rows
    ]


@router.post("/api/v1/projects/{project_id}/circuits", response_model=CircuitOut, status_code=201)
async def create_circuit(
    project_id: str, body: CircuitIn, request: Request, session: AsyncSession = Depends(get_session)
) -> CircuitOut:
    principal = _principal(request)
    _require_writer(principal)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    await _project(session, tenant_id, project_id)
    board = await session.scalar(select(Board).where(Board.id == body.board_id, Board.tenant_id == tenant_id))
    if board is None or board.project_id != project_id:
        raise HTTPException(status_code=404, detail="No encontrado")
    circuit = Circuit(id=str(uuid4()), tenant_id=tenant_id, project_id=project_id, **body.model_dump())
    session.add(circuit)
    await session.commit()
    return CircuitOut(id=circuit.id, project_id=project_id, **body.model_dump())


@router.post("/api/v1/projects/{project_id}/equipment", response_model=EquipmentOut, status_code=201)
async def create_equipment(
    project_id: str, body: EquipmentIn, request: Request, session: AsyncSession = Depends(get_session)
) -> EquipmentOut:
    principal = _principal(request)
    _require_writer(principal)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    await _project(session, tenant_id, project_id)
    item = Equipment(
        id=str(uuid4()),
        tenant_id=tenant_id,
        project_id=project_id,
        properties_json={},
        **body.model_dump(),
    )
    session.add(item)
    await session.commit()
    return EquipmentOut(id=item.id, project_id=project_id, **body.model_dump())


@router.post("/api/v1/projects/{project_id}/deliverables", response_model=DeliverableOut, status_code=201)
async def create_deliverable(
    project_id: str, body: DeliverableIn, request: Request, session: AsyncSession = Depends(get_session)
) -> DeliverableOut:
    principal = _principal(request)
    _require_writer(principal)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    await _project(session, tenant_id, project_id)
    item = Deliverable(
        id=str(uuid4()),
        tenant_id=tenant_id,
        project_id=project_id,
        revision="A",
        status="draft",
        **body.model_dump(),
    )
    session.add(item)
    await session.commit()
    return DeliverableOut(id=item.id, project_id=project_id, revision="A", status="draft", **body.model_dump())
