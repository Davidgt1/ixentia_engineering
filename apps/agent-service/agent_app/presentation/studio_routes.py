from __future__ import annotations

import asyncio
import re
import time
from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, Response
from ixentia_obs import get_logger
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from agent_app.application import llm, llm_agent, studio
from agent_app.application.knowledge import default_knowledge
from agent_app.application.library_client import LibraryUnavailable, library_source
from agent_app.application.llm import LLMError
from agent_app.application.pem_client import PemForbidden, PemUnavailable, pem_source
from agent_app.application.retrieval import LIBRARY_PREFIX, REBT_SOURCE, retrieve
from agent_app.application.specialists import SPECIALISTS, TaskContext
from agent_app.domain.contracts import AgentResult
from agent_app.domain.studio import SLUG, AgentConfig, AgentKnowledge, AgentTool, Evidence, SkillConfig, SkillRef
from agent_app.infrastructure.db import get_session
from agent_app.infrastructure.models import StudioAgent, StudioAgentVersion, StudioSkill, StudioSkillVersion

router = APIRouter(prefix="/api/v1/agents/studio")
LOG = get_logger("agent-service")
ROLES = {"admin", "engineer", "reviewer", "viewer"}
TESTERS = {"admin", "engineer", "reviewer"}
ADMINS = {"admin"}
UUID = {"min_length": 36, "max_length": 36}
TEST_TIMEOUT_S = 20
TEST_SLOTS = asyncio.Semaphore(4)
LLM_SLOTS = asyncio.Semaphore(2)
ERRORS = {404: "No encontrado", 409: "Conflicto", 422: "Datos no validos", 503: "Servicio no disponible"}
SOURCE_REF = re.compile(r"^(rebt-boe-codigo-326|doc\.[0-9a-f-]{36})$")


class AgentCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(pattern=SLUG)
    config: AgentConfig


class AgentUpdateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    base_version: int = Field(ge=1)
    config: AgentConfig
    note: str = Field(default="", max_length=200)


class DuplicateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(pattern=SLUG)
    name: str = Field(min_length=2, max_length=80)


class StatusIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: str = Field(pattern="^(publish|disable|enable|archive|unarchive)$")


class RestoreIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)


class SkillCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(pattern=SLUG)
    config: SkillConfig


class SkillUpdateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    base_version: int = Field(ge=1)
    config: SkillConfig
    note: str = Field(default="", max_length=200)


class SkillStatusIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: str = Field(pattern="^(publish|archive|unarchive)$")


class AgentTestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: str | None = Field(default=None, min_length=36, max_length=36)
    instruction: str = Field(default="", max_length=2000)


class GenerateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    description: str = Field(min_length=20, max_length=2000)


class GenerateOut(BaseModel):
    slug: str
    config: AgentConfig
    warnings: list[str]
    persisted: bool


class KnowledgeSearchOut(BaseModel):
    query: str
    evidence: list[Evidence]
    warnings: list[str]


class AgentOut(BaseModel):
    id: str
    slug: str
    name: str
    description: str
    kind: str
    department: str
    status: str
    is_system: bool
    system_agent_id: str | None
    current_version: int
    published_version: int | None
    skills: int
    tools: int
    knowledge: int
    updated_by: str
    updated_at: datetime


class AgentDetailOut(AgentOut):
    config: AgentConfig
    executable: bool


class VersionOut(BaseModel):
    version: int
    note: str
    created_by: str
    created_at: datetime
    config: dict


class SkillOut(BaseModel):
    id: str
    slug: str
    name: str
    description: str
    status: str
    is_system: bool
    current_version: int
    tags: list[str]
    used_by: list[str]
    updated_by: str
    updated_at: datetime


class SkillDetailOut(SkillOut):
    config: SkillConfig


class EventOut(BaseModel):
    entity: str
    entity_id: str
    entity_name: str
    action: str
    detail: str
    actor_id: str
    created_at: datetime


class OverviewOut(BaseModel):
    agents_total: int
    agents_system: int
    agents_by_status: dict[str, int]
    agents_by_kind: dict[str, int]
    skills_total: int
    skills_system: int
    tools_real: int
    tools_mock: int
    knowledge: list[AgentKnowledge]
    documents_available: bool
    llm_available: bool
    events_total: int
    recent: list[EventOut]


class ModelOut(BaseModel):
    id: str
    provider: str
    available: bool


class FileOut(BaseModel):
    name: str
    kind: str
    connector_mode: str
    size: int


class AgentTestOut(BaseModel):
    agent_id: str
    persisted: bool
    duration_ms: int
    result: AgentResult
    files: list[FileOut]
    mode: str = "deterministic"
    evidence: list[Evidence] = Field(default_factory=list)
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0


def _principal(request: Request, roles: set[str] = ROLES) -> tuple[str, str]:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    if user.get("role") not in roles:
        raise HTTPException(status_code=403, detail="Prohibido")
    return str(user["tenant_id"]), str(user["sub"])


def _user_token(request: Request) -> str:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    token = request.cookies.get("access_token", "")
    if not token:
        raise HTTPException(status_code=401, detail="No autorizado")
    return token


def _fail(error: studio.StudioError, library: frozenset[str] | None = frozenset()) -> HTTPException:
    if error.code == "knowledge" and library is None:
        return HTTPException(status_code=503, detail="Servicio no disponible")
    return HTTPException(status_code=error.status, detail=ERRORS.get(error.status, "Datos no validos"))


async def _library_docs(request: Request) -> list[dict] | None:
    try:
        return await library_source().documents(_user_token(request))
    except LibraryUnavailable:
        LOG.warning("biblioteca no disponible para el catálogo")
        return None


async def _library(request: Request, config: AgentConfig | None = None) -> frozenset[str] | None:
    """Fuentes `doc.<id>` válidas para el tenant. `None` si document-service no responde."""
    if config is not None and not any(ref.startswith(LIBRARY_PREFIX) for ref in config.knowledge):
        return frozenset()
    docs = await _library_docs(request)
    if docs is None:
        return None
    return frozenset(item.id for item in studio.library_catalog(docs))


def _agent_out(agent: StudioAgent, config: AgentConfig) -> AgentOut:
    return AgentOut(
        id=agent.id,
        slug=agent.slug,
        name=agent.name,
        description=config.description,
        kind=agent.kind,
        department=config.department,
        status=agent.status,
        is_system=agent.is_system,
        system_agent_id=agent.system_agent_id,
        current_version=agent.current_version,
        published_version=agent.published_version,
        skills=len(config.skills),
        tools=len(config.tools),
        knowledge=len(config.knowledge),
        updated_by=agent.updated_by,
        updated_at=agent.updated_at,
    )


async def _agent_detail(session: AsyncSession, agent: StudioAgent) -> AgentDetailOut:
    config = await studio.agent_config(session, agent)
    return AgentDetailOut(
        **_agent_out(agent, config).model_dump(),
        config=config,
        executable=agent.system_agent_id in SPECIALISTS or (not agent.is_system and llm.configured()),
    )


def _skill_out(skill: StudioSkill, config: SkillConfig, usage: dict[str, list[str]]) -> SkillOut:
    return SkillOut(
        id=skill.id,
        slug=skill.slug,
        name=skill.name,
        description=config.description,
        status=skill.status,
        is_system=skill.is_system,
        current_version=skill.current_version,
        tags=list(config.tags),
        used_by=sorted(usage.get(skill.slug, [])),
        updated_by=skill.updated_by,
        updated_at=skill.updated_at,
    )


def _version_out(row: StudioAgentVersion | StudioSkillVersion) -> VersionOut:
    return VersionOut(
        version=row.version, note=row.note, created_by=row.created_by, created_at=row.created_at, config=row.config
    )


# Panel y catálogos


@router.get("/overview", response_model=OverviewOut)
async def overview(request: Request, session: AsyncSession = Depends(get_session)) -> OverviewOut:
    tenant_id, _actor = _principal(request)
    await studio.ensure_system(session, tenant_id)
    agents = await studio.list_agents(session, tenant_id)
    skills = await studio.list_skills(session, tenant_id)
    by_status: dict[str, int] = {}
    by_kind: dict[str, int] = {}
    for agent, _config in agents:
        by_status[agent.status] = by_status.get(agent.status, 0) + 1
        by_kind[agent.kind] = by_kind.get(agent.kind, 0) + 1
    docs = await _library_docs(request)
    return OverviewOut(
        agents_total=len(agents),
        agents_system=sum(1 for agent, _ in agents if agent.is_system),
        agents_by_status=by_status,
        agents_by_kind=by_kind,
        skills_total=len(skills),
        skills_system=sum(1 for skill, _ in skills if skill.is_system),
        tools_real=sum(1 for item in studio.TOOLS if item.mode == "real"),
        tools_mock=sum(1 for item in studio.TOOLS if item.mode != "real"),
        knowledge=studio.knowledge_catalog() + studio.library_catalog(docs or []),
        documents_available=docs is not None,
        llm_available=any(item["available"] for item in studio.model_catalog()),
        events_total=await studio.count_events(session, tenant_id),
        recent=[
            EventOut(
                entity=row.entity,
                entity_id=row.entity_id,
                entity_name=row.entity_name,
                action=row.action,
                detail=row.detail,
                actor_id=row.actor_id,
                created_at=row.created_at,
            )
            for row in await studio.recent_events(session, tenant_id)
        ],
    )


@router.get("/tools", response_model=list[AgentTool])
async def tools(request: Request) -> list[AgentTool]:
    _principal(request)
    return list(studio.TOOLS)


@router.get("/knowledge", response_model=list[AgentKnowledge])
async def knowledge(request: Request) -> list[AgentKnowledge]:
    _principal(request)
    return studio.knowledge_catalog() + studio.library_catalog(await _library_docs(request) or [])


@router.get("/knowledge/search", response_model=KnowledgeSearchOut)
async def knowledge_search(
    request: Request,
    q: str = Query(min_length=2, max_length=300),
    source: list[str] = Query(default=[], max_length=20),
) -> KnowledgeSearchOut:
    """Búsqueda combinada REBT + biblioteca. Sin `source` busca en todo lo que el usuario puede leer."""
    _principal(request)
    if any(not SOURCE_REF.match(item) for item in source):
        raise HTTPException(status_code=422, detail="Datos no validos")
    sources = source or [REBT_SOURCE]
    evidence, warnings = await retrieve(q, sources, _user_token(request), limit=10, all_library=not source)
    return KnowledgeSearchOut(query=q, evidence=evidence, warnings=warnings)


@router.get("/models", response_model=list[ModelOut])
async def models(request: Request) -> list[ModelOut]:
    _principal(request)
    return [ModelOut(**item) for item in studio.model_catalog()]


# Agentes


@router.get("/agents", response_model=list[AgentOut])
async def list_agents(request: Request, session: AsyncSession = Depends(get_session)) -> list[AgentOut]:
    tenant_id, _actor = _principal(request)
    await studio.ensure_system(session, tenant_id)
    return [_agent_out(agent, config) for agent, config in await studio.list_agents(session, tenant_id)]


@router.post("/agents", response_model=AgentDetailOut, status_code=201)
async def create_agent(
    body: AgentCreateIn, request: Request, session: AsyncSession = Depends(get_session)
) -> AgentDetailOut:
    tenant_id, actor = _principal(request, ADMINS)
    await studio.ensure_system(session, tenant_id)
    library = await _library(request, body.config)
    try:
        agent = await studio.create_agent(session, tenant_id, actor, body.slug, body.config, library or frozenset())
    except studio.StudioError as exc:
        raise _fail(exc, library) from exc
    LOG.info("studio agente creado", extra={"tenant_id": tenant_id, "agent": agent.id})
    return await _agent_detail(session, agent)


@router.get("/agents/{agent_id}", response_model=AgentDetailOut)
async def get_agent(
    request: Request, agent_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> AgentDetailOut:
    tenant_id, _actor = _principal(request)
    try:
        return await _agent_detail(session, await studio.get_agent(session, tenant_id, agent_id))
    except studio.StudioError as exc:
        raise _fail(exc) from exc


@router.put("/agents/{agent_id}", response_model=AgentDetailOut)
async def update_agent(
    body: AgentUpdateIn, request: Request, agent_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> AgentDetailOut:
    tenant_id, actor = _principal(request, ADMINS)
    library = await _library(request, body.config)
    try:
        agent = await studio.update_agent(
            session, tenant_id, actor, agent_id, body.base_version, body.config, body.note, library or frozenset()
        )
    except studio.StudioError as exc:
        raise _fail(exc, library) from exc
    return await _agent_detail(session, agent)


@router.post("/agents/{agent_id}/duplicate", response_model=AgentDetailOut, status_code=201)
async def duplicate_agent(
    body: DuplicateIn, request: Request, agent_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> AgentDetailOut:
    tenant_id, actor = _principal(request, ADMINS)
    library = await _library(request)
    try:
        agent = await studio.duplicate_agent(
            session, tenant_id, actor, agent_id, body.slug, body.name, library or frozenset()
        )
    except studio.StudioError as exc:
        raise _fail(exc, library) from exc
    return await _agent_detail(session, agent)


@router.post("/agents/{agent_id}/status", response_model=AgentDetailOut)
async def agent_status(
    body: StatusIn, request: Request, agent_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> AgentDetailOut:
    tenant_id, actor = _principal(request, ADMINS)
    library = await _library(request) if body.action == "publish" else frozenset()
    try:
        agent = await studio.change_agent_status(
            session, tenant_id, actor, agent_id, body.action, library or frozenset()
        )
    except studio.StudioError as exc:
        raise _fail(exc, library) from exc
    return await _agent_detail(session, agent)


@router.delete("/agents/{agent_id}", status_code=204)
async def delete_agent(
    request: Request, agent_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> Response:
    tenant_id, actor = _principal(request, ADMINS)
    try:
        await studio.delete_agent(session, tenant_id, actor, agent_id)
    except studio.StudioError as exc:
        raise _fail(exc) from exc
    return Response(status_code=204)


@router.get("/agents/{agent_id}/versions", response_model=list[VersionOut])
async def agent_versions(
    request: Request, agent_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> list[VersionOut]:
    tenant_id, _actor = _principal(request)
    try:
        return [_version_out(row) for row in await studio.agent_versions(session, tenant_id, agent_id)]
    except studio.StudioError as exc:
        raise _fail(exc) from exc


@router.post("/agents/{agent_id}/restore", response_model=AgentDetailOut)
async def restore_agent(
    body: RestoreIn, request: Request, agent_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> AgentDetailOut:
    tenant_id, actor = _principal(request, ADMINS)
    library = await _library(request)
    try:
        agent = await studio.restore_agent(session, tenant_id, actor, agent_id, body.version, library or frozenset())
    except studio.StudioError as exc:
        raise _fail(exc, library) from exc
    return await _agent_detail(session, agent)


async def _snapshot(project_id: str, token: str) -> tuple[dict, list[dict]]:
    try:
        pem = await pem_source().snapshot(project_id, token)
        changes = await pem_source().changes(project_id, token)
    except PemForbidden as exc:
        raise HTTPException(status_code=403, detail="Prohibido") from exc
    except PemUnavailable as exc:
        raise HTTPException(status_code=503, detail="Servicio no disponible") from exc
    if str(pem.get("project", {}).get("id")) != project_id:
        raise HTTPException(status_code=404, detail="No encontrado")
    return pem, changes


async def _test_custom(
    body: AgentTestIn, request: Request, session: AsyncSession, agent: StudioAgent, tenant_id: str, actor: str
) -> AgentTestOut:
    """Prueba con el modelo. No guarda nada en el expediente: las propuestas vuelven como sugerencia."""
    if agent.status not in {"draft", "active"}:
        raise HTTPException(status_code=409, detail="Conflicto")
    config = await studio.agent_config(session, agent)
    try:
        model = studio.resolve_model(config)
    except studio.StudioError as exc:
        raise _fail(exc) from exc
    token = _user_token(request)
    pem = None
    if body.project_id and "project.read" in config.tools:
        pem, _changes = await _snapshot(body.project_id, token)
    skills = await studio.agent_skill_texts(session, tenant_id, config)
    budget = config.limits.timeout_s * (llm_agent.MAX_REPAIRS + 1) + 15
    started = time.monotonic()
    async with LLM_SLOTS:
        try:
            run = await asyncio.wait_for(
                llm_agent.run_agent(
                    config=config,
                    agent_slug=agent.slug,
                    skills=skills,
                    instruction=body.instruction,
                    project_id=body.project_id or "",
                    pem=pem,
                    user_token=token,
                    model=model,
                ),
                timeout=budget,
            )
        except TimeoutError as exc:
            raise HTTPException(status_code=504, detail="Tiempo agotado") from exc
        except LLMError as exc:
            LOG.warning("proveedor de modelos fallido", extra={"tenant_id": tenant_id, "code": str(exc)})
            status = 504 if str(exc) == "tiempo" else 503
            raise HTTPException(status_code=status, detail="Servicio no disponible") from exc
    await studio.record(session, tenant_id, actor, "agent", agent.id, agent.name, "tested", run.result.status)
    await session.commit()
    LOG.info(
        "prueba de agente con modelo",
        extra={
            "tenant_id": tenant_id,
            "agent": agent.id,
            "tokens_in": run.input_tokens,
            "tokens_out": run.output_tokens,
        },
    )
    return AgentTestOut(
        agent_id=agent.id,
        persisted=False,
        duration_ms=int((time.monotonic() - started) * 1000),
        result=run.result,
        files=[],
        mode="llm",
        evidence=run.evidence,
        model=run.model,
        input_tokens=run.input_tokens,
        output_tokens=run.output_tokens,
    )


@router.post("/agents/generate", response_model=GenerateOut)
async def generate_agent(
    body: GenerateIn, request: Request, session: AsyncSession = Depends(get_session)
) -> GenerateOut:
    """Borrador de configuración generado por el modelo. No se guarda: el administrador lo revisa."""
    tenant_id, _actor = _principal(request, ADMINS)
    if not llm.configured():
        raise HTTPException(status_code=503, detail="Servicio no disponible")
    await studio.ensure_system(session, tenant_id)
    skills = [skill.slug for skill, _ in await studio.list_skills(session, tenant_id) if skill.status == "active"]
    sources = [
        item.id for item in studio.knowledge_catalog() + studio.library_catalog(await _library_docs(request) or [])
    ]
    tools = sorted(studio.TOOL_IDS)
    async with LLM_SLOTS:
        try:
            data = await llm_agent.draft_config(
                body.description, tools=tools, skills=skills, knowledge=sources, model=llm.default_model()
            )
        except LLMError as exc:
            LOG.warning("generación de agente fallida", extra={"tenant_id": tenant_id, "code": str(exc)})
            raise HTTPException(status_code=503, detail="Servicio no disponible") from exc
    warnings: list[str] = []

    def keep(values: object, allowed: list[str], label: str) -> list[str]:
        items = [str(item) for item in values] if isinstance(values, list) else []
        kept = list(dict.fromkeys(item for item in items if item in allowed))[:20]
        if len(kept) < len(items):
            warnings.append(f"Se han quitado {label} que no existen en el catálogo.")
        return kept

    slug = re.sub(r"[^a-z0-9-]+", "-", str(data.get("slug", "")).lower()).strip("-")[:60]
    if not re.fullmatch(SLUG, slug or ""):
        slug = f"agente-{uuid4().hex[:8]}"
    kind = data.get("kind") if data.get("kind") in studio.CUSTOM_KINDS else "llm"
    try:
        config = AgentConfig(
            name=str(data.get("name", ""))[:80] or "Agente generado",
            description=str(data.get("description", ""))[:500],
            kind=kind,
            department=str(data.get("department", ""))[:40],
            instructions=str(data.get("instructions", ""))[:20_000],
            skills=[SkillRef(skill_id=item) for item in keep(data.get("skills"), skills, "skills")],
            tools=keep(data.get("tools"), tools, "herramientas"),
            knowledge=keep(data.get("knowledge"), sources, "fuentes"),
        )
    except ValidationError as exc:
        raise HTTPException(status_code=502, detail="Respuesta del modelo no valida") from exc
    if len(config.instructions.strip()) < studio.MIN_INSTRUCTIONS:
        warnings.append("Las instrucciones son demasiado cortas para publicar; complétalas.")
    return GenerateOut(slug=slug, config=config, warnings=warnings, persisted=False)


@router.post("/agents/{agent_id}/test", response_model=AgentTestOut)
async def test_agent(
    body: AgentTestIn, request: Request, agent_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> AgentTestOut:
    tenant_id, actor = _principal(request, TESTERS)
    try:
        agent = await studio.get_agent(session, tenant_id, agent_id)
    except studio.StudioError as exc:
        raise _fail(exc) from exc
    if not agent.is_system:
        return await _test_custom(body, request, session, agent, tenant_id, actor)
    specialist = SPECIALISTS.get(agent.system_agent_id or "")
    if specialist is None or agent.status != "active":
        raise HTTPException(status_code=409, detail="Conflicto")
    if body.project_id is None:
        raise HTTPException(status_code=422, detail="Datos no validos")
    token = _user_token(request)
    pem, changes = await _snapshot(body.project_id, token)
    context = TaskContext(
        task_id=str(uuid4()),
        project_id=body.project_id,
        pem=pem,
        kb=default_knowledge(),
        changes=changes,
        instruction=body.instruction,
    )
    started = time.monotonic()
    async with TEST_SLOTS:
        try:
            output = await asyncio.wait_for(asyncio.to_thread(specialist, context), timeout=TEST_TIMEOUT_S)
        except TimeoutError as exc:
            raise HTTPException(status_code=504, detail="Tiempo agotado") from exc
        except Exception as exc:
            LOG.warning("prueba de agente fallida", extra={"tenant_id": tenant_id, "agent": agent.id})
            raise HTTPException(status_code=500, detail="Error interno") from exc
    await studio.record(session, tenant_id, actor, "agent", agent.id, agent.name, "tested", output.result.status)
    await session.commit()
    return AgentTestOut(
        agent_id=agent.id,
        persisted=False,
        duration_ms=int((time.monotonic() - started) * 1000),
        result=output.result,
        files=[
            FileOut(name=item.name, kind=item.kind, connector_mode=item.connector_mode, size=len(item.content))
            for item in output.files
        ],
    )


# Skills


@router.get("/skills", response_model=list[SkillOut])
async def list_skills(request: Request, session: AsyncSession = Depends(get_session)) -> list[SkillOut]:
    tenant_id, _actor = _principal(request)
    await studio.ensure_system(session, tenant_id)
    usage = await studio.skill_usage(session, tenant_id)
    return [_skill_out(skill, config, usage) for skill, config in await studio.list_skills(session, tenant_id)]


async def _skill_detail(session: AsyncSession, skill: StudioSkill) -> SkillDetailOut:
    config = await studio.skill_config(session, skill)
    usage = await studio.skill_usage(session, skill.tenant_id)
    return SkillDetailOut(**_skill_out(skill, config, usage).model_dump(), config=config)


@router.post("/skills", response_model=SkillDetailOut, status_code=201)
async def create_skill(
    body: SkillCreateIn, request: Request, session: AsyncSession = Depends(get_session)
) -> SkillDetailOut:
    tenant_id, actor = _principal(request, ADMINS)
    await studio.ensure_system(session, tenant_id)
    try:
        skill = await studio.create_skill(session, tenant_id, actor, body.slug, body.config)
    except studio.StudioError as exc:
        raise _fail(exc) from exc
    return await _skill_detail(session, skill)


@router.get("/skills/{skill_id}", response_model=SkillDetailOut)
async def get_skill(
    request: Request, skill_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> SkillDetailOut:
    tenant_id, _actor = _principal(request)
    try:
        return await _skill_detail(session, await studio.get_skill(session, tenant_id, skill_id))
    except studio.StudioError as exc:
        raise _fail(exc) from exc


@router.put("/skills/{skill_id}", response_model=SkillDetailOut)
async def update_skill(
    body: SkillUpdateIn, request: Request, skill_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> SkillDetailOut:
    tenant_id, actor = _principal(request, ADMINS)
    try:
        skill = await studio.update_skill(
            session, tenant_id, actor, skill_id, body.base_version, body.config, body.note
        )
    except studio.StudioError as exc:
        raise _fail(exc) from exc
    return await _skill_detail(session, skill)


@router.post("/skills/{skill_id}/status", response_model=SkillDetailOut)
async def skill_status(
    body: SkillStatusIn, request: Request, skill_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> SkillDetailOut:
    tenant_id, actor = _principal(request, ADMINS)
    try:
        skill = await studio.change_skill_status(session, tenant_id, actor, skill_id, body.action)
    except studio.StudioError as exc:
        raise _fail(exc) from exc
    return await _skill_detail(session, skill)


@router.delete("/skills/{skill_id}", status_code=204)
async def delete_skill(
    request: Request, skill_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> Response:
    tenant_id, actor = _principal(request, ADMINS)
    try:
        await studio.delete_skill(session, tenant_id, actor, skill_id)
    except studio.StudioError as exc:
        raise _fail(exc) from exc
    return Response(status_code=204)


@router.get("/skills/{skill_id}/versions", response_model=list[VersionOut])
async def skill_versions(
    request: Request, skill_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> list[VersionOut]:
    tenant_id, _actor = _principal(request)
    try:
        return [_version_out(row) for row in await studio.skill_versions(session, tenant_id, skill_id)]
    except studio.StudioError as exc:
        raise _fail(exc) from exc


@router.post("/skills/{skill_id}/restore", response_model=SkillDetailOut)
async def restore_skill(
    body: RestoreIn, request: Request, skill_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> SkillDetailOut:
    tenant_id, actor = _principal(request, ADMINS)
    try:
        skill = await studio.restore_skill(session, tenant_id, actor, skill_id, body.version)
    except studio.StudioError as exc:
        raise _fail(exc) from exc
    return await _skill_detail(session, skill)
