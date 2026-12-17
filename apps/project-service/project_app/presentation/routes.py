from __future__ import annotations

import re
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from ixentia_sdk.events import EventEnvelope
from ixentia_sdk.outbox import OutboxMessage
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from project_app.infrastructure.db import bind_tenant, get_session
from project_app.infrastructure.models import Board, Circuit, Deliverable, Equipment, PemChange, Project

router = APIRouter()
WRITERS = {"admin", "engineer"}


class ProjectIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)
    project_type: str = Field(default="bt", max_length=40)
    country: str = Field(default="ES", max_length=80)
    region: str = Field(default="", max_length=80)
    building_use: str = Field(default="", max_length=40)


class ProjectOut(BaseModel):
    id: str
    code: str
    name: str
    project_type: str
    country: str
    region: str
    status: str
    revision: str
    building_use: str = ""
    pem_version: int = 1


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
    section_mm2: float | None = Field(default=None, ge=0.5, le=630)
    protection_a: int | None = Field(default=None, ge=1, le=6300)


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
        building_use=project.building_use,
        pem_version=project.pem_version,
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
        building_use=body.building_use,
        pem_version=1,
        premises_json={},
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


@router.get("/api/v1/projects/{project_id}/circuits", response_model=list[CircuitOut])
async def list_circuits(
    project_id: str, request: Request, session: AsyncSession = Depends(get_session)
) -> list[CircuitOut]:
    principal = _principal(request)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    await _project(session, tenant_id, project_id)
    rows = (
        await session.scalars(select(Circuit).where(Circuit.project_id == project_id, Circuit.tenant_id == tenant_id))
    ).all()
    return [_circuit_out(row) for row in rows]


def _circuit_out(row: Circuit) -> CircuitOut:
    return CircuitOut(
        id=row.id,
        project_id=row.project_id,
        board_id=row.board_id,
        tag=row.tag,
        description=row.description,
        voltage_v=row.voltage_v,
        phases=row.phases,
        power_w=row.power_w,
        length_m=row.length_m,
        section_mm2=row.section_mm2,
        protection_a=row.protection_a,
    )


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


@router.get("/api/v1/projects/{project_id}/equipment", response_model=list[EquipmentOut])
async def list_equipment(
    project_id: str, request: Request, session: AsyncSession = Depends(get_session)
) -> list[EquipmentOut]:
    principal = _principal(request)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    await _project(session, tenant_id, project_id)
    rows = (
        await session.scalars(
            select(Equipment).where(Equipment.project_id == project_id, Equipment.tenant_id == tenant_id)
        )
    ).all()
    return [
        EquipmentOut(
            id=row.id,
            project_id=row.project_id,
            tag=row.tag,
            asset_type=row.asset_type,
            manufacturer=row.manufacturer,
            model=row.model,
        )
        for row in rows
    ]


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


@router.get("/api/v1/projects/{project_id}/deliverables", response_model=list[DeliverableOut])
async def list_deliverables(
    project_id: str, request: Request, session: AsyncSession = Depends(get_session)
) -> list[DeliverableOut]:
    principal = _principal(request)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    await _project(session, tenant_id, project_id)
    rows = (
        await session.scalars(
            select(Deliverable).where(Deliverable.project_id == project_id, Deliverable.tenant_id == tenant_id)
        )
    ).all()
    return [
        DeliverableOut(
            id=row.id,
            project_id=row.project_id,
            code=row.code,
            name=row.name,
            discipline=row.discipline,
            revision=row.revision,
            status=row.status,
        )
        for row in rows
    ]


SECTIONS_MM2 = {1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240, 300}
PROTECTIONS_A = {6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 400, 630}
OPERATION_FIELDS = {
    "set_circuit_power": "power_w",
    "set_circuit_length": "length_m",
    "set_circuit_section": "section_mm2",
    "set_circuit_protection": "protection_a",
}
APPROVERS = {"admin", "reviewer"}


class LoadIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=80)
    power_w: int = Field(ge=1, le=10_000_000)
    length_m: int = Field(ge=1, le=100_000)
    phases: int = Field(default=1)

    @field_validator("name")
    @classmethod
    def _name(cls, value: str) -> str:
        return _plain(value, 80)

    @field_validator("phases")
    @classmethod
    def _phases(cls, value: int) -> int:
        if value not in {1, 3}:
            raise ValueError("fases")
        return value


class PremisesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    apply: bool = False
    intent: str = Field(default="", max_length=2000)
    procedure: str = Field(default="", pattern="^(|legalizacion|ejecucion)$")
    building_use: str = Field(default="", max_length=40)
    use_note: str = Field(default="", max_length=40)
    holder: str = Field(default="", max_length=200)
    author: str = Field(default="", max_length=200)
    cadastral_ref: str = Field(default="", max_length=30)
    place: str = Field(default="", max_length=120)
    voltage_v: int | None = None
    phases: int | None = None
    earthing: str = Field(default="", pattern="^(|TT|TN|IT)$")
    simultaneity: float | None = Field(default=None, gt=0, le=1)
    area_m2: float | None = Field(default=None, gt=0, le=100_000)
    public_area_m2: float | None = Field(default=None, gt=0, le=100_000)
    lighting: str = Field(default="", pattern="^(|si|no)$")
    emergency: str = Field(default="", pattern="^(|si|no)$")
    plans: str = Field(default="", pattern="^(|si|no)$")
    loads: list[LoadIn] = Field(default_factory=list, max_length=40)

    @field_validator("intent", "building_use", "use_note", "holder", "author", "place")
    @classmethod
    def _text(cls, value: str) -> str:
        return _plain(value, 2000)

    @field_validator("cadastral_ref")
    @classmethod
    def _cadastre(cls, value: str) -> str:
        text = _plain(value, 30)
        if text and re.fullmatch(r"[A-Za-z0-9]{7,30}", text) is None:
            raise ValueError("catastro")
        return text

    @field_validator("voltage_v")
    @classmethod
    def _voltage(cls, value: int | None) -> int | None:
        if value not in {None, 230, 400}:
            raise ValueError("tension")
        return value

    @field_validator("phases")
    @classmethod
    def _board_phases(cls, value: int | None) -> int | None:
        if value not in {None, 1, 3}:
            raise ValueError("fases")
        return value


class LoadOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    power_w: int
    length_m: int
    phases: int


class PremisesOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    intent: str = ""
    procedure: str = ""
    building_use: str = ""
    use_note: str = ""
    holder: str = ""
    author: str = ""
    cadastral_ref: str = ""
    place: str = ""
    voltage_v: int | None = None
    phases: int | None = None
    earthing: str = ""
    simultaneity: float | None = None
    area_m2: float | None = None
    public_area_m2: float | None = None
    lighting: str = ""
    emergency: str = ""
    plans: str = ""
    loads: list[LoadOut] = Field(default_factory=list)
    pending: list[str] = Field(default_factory=list)


class PemOut(BaseModel):
    project: ProjectOut
    boards: list[BoardOut]
    circuits: list[CircuitOut]
    equipment: list[EquipmentOut]
    deliverables: list[DeliverableOut]
    premises: PremisesOut


class OperationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    base_version: int = Field(ge=1, le=1_000_000)
    operation: str = Field(
        pattern="^(set_circuit_power|set_circuit_length|set_circuit_section|set_circuit_protection)$"
    )
    target_id: str = Field(min_length=36, max_length=36)
    value: float = Field(ge=0, le=10_000_000)
    proposal_id: str | None = Field(default=None, min_length=36, max_length=36)


class PemChangeOut(BaseModel):
    id: str
    version: int
    operation: str
    target_id: str
    before: dict
    after: dict
    actor_id: str
    proposal_id: str | None
    created_at: datetime


def _change_out(row: PemChange) -> PemChangeOut:
    return PemChangeOut(
        id=row.id,
        version=row.version,
        operation=row.operation,
        target_id=row.target_id,
        before=row.before,
        after=row.after,
        actor_id=row.actor_id,
        proposal_id=row.proposal_id,
        created_at=row.created_at,
    )


def _checked_value(operation: str, value: float) -> float | int:
    if operation == "set_circuit_section":
        if value not in SECTIONS_MM2:
            raise HTTPException(status_code=422, detail="Datos no validos")
        return float(value)
    if operation == "set_circuit_protection":
        if value not in PROTECTIONS_A:
            raise HTTPException(status_code=422, detail="Datos no validos")
        return int(value)
    if value != int(value):
        raise HTTPException(status_code=422, detail="Datos no validos")
    return int(value)


_OCCUPANCY = frozenset({"comercio", "oficinas", "sanitario", "comercio_sanitario"})
_LIGHT = ("alumbrado", "iluminacion", "iluminación", "luminaria", "emergencia")
_OBJETO = "Objeto: qué quiere el cliente, en una frase"
_TRAMITE = "Trámite: legalización o ejecución"
_USO = "Uso: bar, restaurante, cafetería, hotel, comercio, oficina u óptica (pública concurrencia)"
_TITULAR = "Titular: nombre del titular de la instalación"
_INGENIERO = "Ingeniero: nombre de quien firma el proyecto"
_CATASTRO = "Referencia catastral: de 7 a 30 letras o números"
_LUGAR = "Emplazamiento: municipio"
_SUMINISTRO = "Suministro: 230 V monofásico o 400 V trifásico, y tierra TT, TN o IT"
_SIMULT = "Simultaneidad: coeficiente entre 0 y 1, según cómo vayan a funcionar los equipos"
_AREA = "Superficie útil: metros cuadrados del local"
_PUBLICO = "Público: metros cuadrados de atención al público, sin pasillos ni servicios"
_LUZ = "Iluminación: sí o no, si arquitectura ya dio la distribución de luminarias"
_EMERG = "Emergencias: sí o no, si el alumbrado de emergencia ya está definido"
_PLANOS = "Planos: sí o no, si hay plano de planta con mecanismos y alumbrado"
_CARGAS = "Receptores: una línea por equipo, como «- horno 7000 W 12 m»"
_FASES = "Receptores: el suministro es monofásico y hay un equipo trifásico; unifica las fases"


def _plain(value: object, limit: int) -> str:
    return " ".join(str(value or "").replace("#", " ").replace("`", " ").split())[:limit]


def _pending(body: PremisesIn) -> list[str]:
    lines: list[str] = []
    if len(body.intent) < 10:
        lines.append(_OBJETO)
    if body.procedure not in {"legalizacion", "ejecucion"}:
        lines.append(_TRAMITE)
    if len(body.building_use) < 2:
        lines.append(_USO)
    if len(body.holder) < 2:
        lines.append(_TITULAR)
    if len(body.author) < 2:
        lines.append(_INGENIERO)
    if re.fullmatch(r"[A-Za-z0-9]{7,30}", body.cadastral_ref) is None:
        lines.append(_CATASTRO)
    if len(body.place) < 2:
        lines.append(_LUGAR)
    if body.voltage_v not in {230, 400} or body.phases not in {1, 3} or body.earthing not in {"TT", "TN", "IT"}:
        lines.append(_SUMINISTRO)
    elif (body.voltage_v == 230 and body.phases != 1) or (body.voltage_v == 400 and body.phases != 3):
        lines.append(_SUMINISTRO)
    if body.simultaneity is None:
        lines.append(_SIMULT)
    if body.area_m2 is None:
        lines.append(_AREA)
    if body.building_use.lower() in _OCCUPANCY and body.public_area_m2 is None:
        lines.append(_PUBLICO)
    if body.lighting not in {"si", "no"}:
        lines.append(_LUZ)
    if body.emergency not in {"si", "no"}:
        lines.append(_EMERG)
    if body.plans not in {"si", "no"}:
        lines.append(_PLANOS)
    if not body.loads:
        lines.append(_CARGAS)
    elif body.phases == 1 and any(item.phases == 3 for item in body.loads):
        lines.append(_FASES)
    return lines


def _stored(body: PremisesIn) -> dict:
    data = body.model_dump()
    data.pop("apply", None)
    return data


def _premises_out(raw: object) -> PremisesOut:
    data = raw if isinstance(raw, dict) else {}
    try:
        body = PremisesIn.model_validate({**_stored_defaults(), **data, "apply": False})
    except Exception:
        body = PremisesIn()
    return PremisesOut(**_stored(body), pending=_pending(body))


def _stored_defaults() -> dict:
    return PremisesIn().model_dump()


def _pem_out(
    project: Project,
    boards: list[BoardOut],
    circuits: list[CircuitOut],
    equipment: list[EquipmentOut],
    deliverables: list[DeliverableOut],
) -> PemOut:
    return PemOut(
        project=_to_project(project),
        boards=boards,
        circuits=circuits,
        equipment=equipment,
        deliverables=deliverables,
        premises=_premises_out(project.premises_json),
    )


@router.post("/api/v1/projects/{project_id}/premises", response_model=PemOut)
async def save_premises(
    project_id: str, body: PremisesIn, request: Request, session: AsyncSession = Depends(get_session)
) -> PemOut:
    principal = _principal(request)
    _require_writer(principal)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    project = await _project(session, tenant_id, project_id)
    if body.apply and _pending(body):
        raise HTTPException(status_code=422, detail="Datos no validos")
    circuits = (
        await session.scalars(select(Circuit).where(Circuit.project_id == project_id, Circuit.tenant_id == tenant_id))
    ).all()
    boards = (
        await session.scalars(select(Board).where(Board.project_id == project_id, Board.tenant_id == tenant_id))
    ).all()
    if body.apply and circuits:
        raise HTTPException(status_code=409, detail="Conflicto")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    project.premises_json = _stored(body)
    if body.building_use:
        project.building_use = body.building_use[:40]
    if body.place:
        project.region = body.place[:80]
    project.updated_at = now
    if body.apply:
        board = boards[0] if boards else None
        if board is not None and (
            board.voltage_v != body.voltage_v or board.phases != body.phases or board.earthing_system != body.earthing
        ):
            raise HTTPException(status_code=409, detail="Conflicto")
        if board is None:
            board = Board(
                id=str(uuid4()),
                tenant_id=tenant_id,
                project_id=project_id,
                tag="CGD",
                name="Cuadro general",
                voltage_v=int(body.voltage_v or 0),
                phases=int(body.phases or 0),
                earthing_system=body.earthing,
            )
            session.add(board)
        for index, load in enumerate(body.loads, start=1):
            phases = 1 if body.phases == 1 else load.phases
            session.add(
                Circuit(
                    id=str(uuid4()),
                    tenant_id=tenant_id,
                    project_id=project_id,
                    board_id=board.id,
                    tag=f"C{index}",
                    description=load.name,
                    load_type="lighting" if any(word in load.name.lower() for word in _LIGHT) else "power",
                    voltage_v=230 if phases == 1 else int(body.voltage_v or 0),
                    phases=phases,
                    power_w=load.power_w,
                    length_m=load.length_m,
                    section_mm2=None,
                    protection_a=None,
                    conductor="Cu",
                )
            )
        project.pem_version += 1
        envelope = EventEnvelope(
            event_id=uuid4(),
            event_type="audit.action.recorded",
            event_version=1,
            occurred_at=now,
            tenant_id=principal["tenant_id"],
            actor_id=str(principal["sub"]),
            correlation_id=uuid4(),
            producer="project-service",
            payload={"action": "project.premises_applied", "project_id": project.id},
        )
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
    return _pem_out(
        project,
        await list_boards(project_id, request, session),
        await list_circuits(project_id, request, session),
        await list_equipment(project_id, request, session),
        await list_deliverables(project_id, request, session),
    )


@router.get("/api/v1/projects/{project_id}/pem", response_model=PemOut)
async def get_pem(project_id: str, request: Request, session: AsyncSession = Depends(get_session)) -> PemOut:
    principal = _principal(request)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    project = await _project(session, tenant_id, project_id)
    return _pem_out(
        project,
        await list_boards(project_id, request, session),
        await list_circuits(project_id, request, session),
        await list_equipment(project_id, request, session),
        await list_deliverables(project_id, request, session),
    )


@router.post("/api/v1/projects/{project_id}/pem/operations", response_model=PemChangeOut, status_code=201)
async def apply_operation(
    project_id: str, body: OperationIn, request: Request, session: AsyncSession = Depends(get_session)
) -> PemChangeOut:
    principal = _principal(request)
    if principal.get("role") not in APPROVERS:
        raise HTTPException(status_code=403, detail="Prohibido")
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    project = await _project(session, tenant_id, project_id)
    if project.pem_version != body.base_version:
        raise HTTPException(status_code=409, detail="Conflicto")
    circuit = await session.scalar(
        select(Circuit).where(
            Circuit.id == body.target_id, Circuit.tenant_id == tenant_id, Circuit.project_id == project_id
        )
    )
    if circuit is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    field = OPERATION_FIELDS[body.operation]
    value = _checked_value(body.operation, body.value)
    before = {field: getattr(circuit, field)}
    setattr(circuit, field, value)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    project.pem_version += 1
    project.updated_at = now
    change = PemChange(
        id=str(uuid4()),
        tenant_id=tenant_id,
        project_id=project_id,
        version=project.pem_version,
        operation=body.operation,
        target_id=body.target_id,
        before=before,
        after={field: value},
        actor_id=str(principal["sub"]),
        proposal_id=body.proposal_id,
        created_at=now,
    )
    session.add(change)
    await session.commit()
    return _change_out(change)


@router.get("/api/v1/projects/{project_id}/pem/changes", response_model=list[PemChangeOut])
async def list_pem_changes(
    project_id: str, request: Request, session: AsyncSession = Depends(get_session)
) -> list[PemChangeOut]:
    principal = _principal(request)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    await _project(session, tenant_id, project_id)
    rows = (
        await session.scalars(
            select(PemChange)
            .where(PemChange.project_id == project_id, PemChange.tenant_id == tenant_id)
            .order_by(PemChange.version.desc())
            .limit(200)
        )
    ).all()
    return [_change_out(row) for row in rows]
