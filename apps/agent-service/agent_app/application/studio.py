"""Knowledge Studio: agentes y skills por tenant, con versiones inmutables.

Los 12 agentes del sistema se materializan en solo lectura. Su comportamiento sigue en
`specialists.py`; aquí solo se describe su configuración real.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from agent_app.application import llm
from agent_app.application.knowledge import default_knowledge
from agent_app.application.retrieval import REBT_SOURCE, library_ref
from agent_app.application.runtime import ACTIVE_AGENTS, SkillRepository
from agent_app.application.specialists import AGENT_LABELS, DELIVERABLES_BY_AGENT
from agent_app.domain import validation as rules
from agent_app.domain.studio import AgentConfig, AgentKnowledge, AgentTool, SkillConfig, SkillRef
from agent_app.infrastructure.models import (
    StudioAgent,
    StudioAgentVersion,
    StudioEvent,
    StudioSkill,
    StudioSkillVersion,
)

SYSTEM_ACTOR = "system"
CUSTOM_KINDS = {"llm", "hybrid"}
MIN_INSTRUCTIONS = 20
CONNECTORS = {
    "electrical-calculation": ["caneco-bt"],
    "cad-unifilar": ["zwcad"],
    "budget-engineer": ["menfis-go"],
}
PROPOSERS = {"electrical-design", "electrical-calculation"}
FILE_WRITERS = {"electrical-calculation", "cad-unifilar", "measurement-engineer", "budget-engineer", "documentation"}
SYSTEM_DESCRIPTIONS = {
    "requirements-engineer": "Comprueba uso, cuadros y circuitos y decide si hace falta proyecto o MTD.",
    "regulations": "Selecciona las ITC aplicables según el uso y las cita con apartado y página.",
    "electrical-design": "Propone protecciones a partir de la intensidad de empleo de cada circuito.",
    "electrical-calculation": "Estima caídas de tensión y secciones y prepara la entrada de Caneco.",
    "cad-unifilar": "Genera el esquema unifilar en DXF a partir del modelo.",
    "equipment": "Resume la aparamenta necesaria por cuadro y circuito.",
    "measurement-engineer": "Saca las mediciones de cable, tubo y protecciones.",
    "budget-engineer": "Prepara el presupuesto en BC3 a partir de las mediciones.",
    "documentation": "Redacta el borrador de memoria técnica con las citas del REBT.",
    "technical-qa": "Revisa la coherencia del expediente y bloquea lo que no cuadra.",
    "revision-impact": "Calcula qué entregables quedan afectados por los cambios aceptados.",
    "chief-engineer": "Resume el estado del expediente y lo que falta para validarlo.",
}
TOOLS: tuple[AgentTool, ...] = (
    AgentTool(
        id="project.read",
        name="Leer el proyecto",
        description="Lee el modelo eléctrico (PEM) con el token del usuario que lanza la tarea.",
        access="read",
        mode="real",
    ),
    AgentTool(
        id="knowledge.search",
        name="Buscar en la normativa",
        description="Busca en el índice del REBT y devuelve ITC, apartado y página.",
        access="read",
        mode="real",
    ),
    AgentTool(
        id="project.propose_change",
        name="Proponer cambios",
        description="Propone sección o protección de un circuito. Solo se aplica si una persona la acepta.",
        access="propose",
        mode="real",
    ),
    AgentTool(
        id="artifacts.write",
        name="Generar documentos",
        description="Genera ficheros del expediente (memoria, DXF, mediciones, BC3) en el área del agente.",
        access="write_internal",
        mode="real",
    ),
    AgentTool(
        id="caneco-bt",
        name="Caneco BT",
        description="Conector de cálculo. Intercambia XML de prueba; no valida un cálculo.",
        access="connector",
        mode="mock",
    ),
    AgentTool(
        id="zwcad",
        name="ZWCAD",
        description="Conector de CAD. El DXF se genera internamente; ZWCAD no está conectado.",
        access="connector",
        mode="mock",
    ),
    AgentTool(
        id="menfis-go",
        name="Menfis GO",
        description="Conector de presupuestos. Exporta XML de prueba.",
        access="connector",
        mode="mock",
    ),
)
TOOL_IDS = {item.id for item in TOOLS}


class StudioError(Exception):
    def __init__(self, status: int, code: str) -> None:
        super().__init__(code)
        self.status = status
        self.code = code


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def knowledge_catalog() -> list[AgentKnowledge]:
    kb = default_knowledge()
    return [
        AgentKnowledge(
            id=REBT_SOURCE,
            name="REBT e ITC",
            knowledge_type="regulatory_requirement",
            available=kb.available,
            chunks=len(kb.chunks),
            detail=kb.edition or "Índice no generado",
        )
    ]


def library_catalog(documents: list[dict]) -> list[AgentKnowledge]:
    """Documentos de la biblioteca del tenant como fuentes asignables (`doc.<id>`)."""
    catalog = []
    for item in documents:
        if item.get("status") == "archived":
            continue
        catalog.append(
            AgentKnowledge(
                id=library_ref(str(item["id"])),
                name=str(item.get("title", ""))[:160],
                knowledge_type=str(item.get("knowledge_type", "")),
                available=item.get("status") in {"processed", "partial"},
                chunks=int((item.get("report") or {}).get("chunks", 0) or 0),
                detail=f"v{item.get('version', 1)} · {item.get('status', '')}",
            )
        )
    return catalog


def resolve_model(config: AgentConfig) -> str:
    """Modelo del agente, siempre dentro del catálogo. Lanza 503 si no hay proveedor."""
    if not llm.configured():
        raise StudioError(503, "llm")
    allowed = {item["id"] for item in model_catalog() if item["available"]}
    model = config.model or llm.default_model()
    if model not in allowed:
        raise StudioError(422, "model")
    return model


def model_catalog() -> list[dict]:
    return [{"id": llm.default_model(), "provider": "anthropic", "available": llm.configured()}]


def _frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not match:
        return {}
    values: dict[str, str] = {}
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        if key.strip() and value.strip():
            values[key.strip()] = value.strip()
    return values


def system_config(agent_id: str) -> AgentConfig:
    department = rules.BY_ID[agent_id]
    label = AGENT_LABELS[agent_id]
    requires = ", ".join(AGENT_LABELS[item] for item in department.requires) or "ninguno"
    deliverables = ", ".join(DELIVERABLES_BY_AGENT.get(agent_id, [])) or "ninguno"
    tools = ["project.read", "knowledge.search"]
    tools += ["project.propose_change"] if agent_id in PROPOSERS else []
    tools += ["artifacts.write"] if agent_id in FILE_WRITERS else []
    tools += CONNECTORS.get(agent_id, [])
    instructions = (
        f"# {label}\n\n"
        "Agente determinista del sistema. Su lógica está en el código del servicio y su salida "
        "cumple el contrato `AgentResult`.\n\n"
        f"- Fase del flujo: {department.phase}\n"
        f"- Depende de: {requires}\n"
        f"- Entregables: {deliverables}\n\n"
        "No se edita desde Knowledge Studio. Para variarlo, duplícalo: la copia nace en borrador."
    )
    return AgentConfig(
        name=label,
        description=SYSTEM_DESCRIPTIONS.get(agent_id, ""),
        kind="deterministic",
        department=label,
        instructions=instructions,
        skills=[SkillRef(skill_id=item) for item in ACTIVE_AGENTS.get(agent_id, [])],
        tools=tools,
        knowledge=[REBT_SOURCE],
    )


async def record(
    session: AsyncSession, tenant_id: str, actor_id: str, entity: str, row_id: str, name: str, action: str, detail=""
) -> None:
    session.add(
        StudioEvent(
            id=str(uuid4()),
            tenant_id=tenant_id,
            actor_id=actor_id[:64],
            entity=entity,
            entity_id=row_id,
            entity_name=name[:80],
            action=action,
            detail=detail[:200],
            created_at=_now(),
        )
    )


def system_skill_config(text: str, slug: str) -> SkillConfig:
    meta = _frontmatter(text)
    body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", text, count=1, flags=re.S).strip()
    return SkillConfig(
        name=(meta.get("name") or slug)[:80],
        description=meta.get("description", "")[:500],
        content=(body or text)[:20_000],
        tags=["sistema"],
    )


def _system_sources() -> tuple[dict[str, SkillConfig], dict[str, AgentConfig], str]:
    repository = SkillRepository()
    skills = {slug: system_skill_config(repository.read(slug), slug) for slug in repository.list_ids()}
    agents = {department.agent_id: system_config(department.agent_id) for department in rules.DEPARTMENTS}
    payload = json.dumps(
        [
            {slug: config.model_dump(mode="json") for slug, config in skills.items()},
            {slug: config.model_dump(mode="json") for slug, config in agents.items()},
        ],
        sort_keys=True,
        ensure_ascii=False,
    )
    return skills, agents, hashlib.sha256(payload.encode()).hexdigest()


# Huella de la fuente ya sincronizada por tenant en este proceso.
_SYNCED: dict[str, str] = {}


async def ensure_system(session: AsyncSession, tenant_id: str) -> None:
    """Materializa skills y agentes del sistema y crea versión nueva si cambia su fuente."""
    skills, agents, digest = _system_sources()
    if _SYNCED.get(tenant_id) == digest:
        return
    now = _now()
    skill_rows = {
        row.slug: row
        for row in await session.scalars(
            select(StudioSkill).where(StudioSkill.tenant_id == tenant_id, StudioSkill.is_system.is_(True))
        )
    }
    for slug, config in skills.items():
        row = skill_rows.get(slug)
        if row is None:
            row = StudioSkill(
                id=str(uuid4()),
                tenant_id=tenant_id,
                slug=slug,
                name=config.name,
                status="active",
                is_system=True,
                current_version=1,
                created_by=SYSTEM_ACTOR,
                updated_by=SYSTEM_ACTOR,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.add(_skill_version(tenant_id, row.id, 1, config, "Skill del sistema", SYSTEM_ACTOR))
            continue
        current = await skill_config(session, row)
        if current.model_dump(mode="json") != config.model_dump(mode="json"):
            row.current_version += 1
            row.name = config.name
            row.updated_by = SYSTEM_ACTOR
            row.updated_at = now
            note = f"Actualizada desde skills/{slug}/SKILL.md"
            session.add(_skill_version(tenant_id, row.id, row.current_version, config, note, SYSTEM_ACTOR))
    agent_rows = {
        row.system_agent_id: row
        for row in await session.scalars(
            select(StudioAgent).where(StudioAgent.tenant_id == tenant_id, StudioAgent.is_system.is_(True))
        )
    }
    for agent_id, config in agents.items():
        row = agent_rows.get(agent_id)
        if row is None:
            row = StudioAgent(
                id=str(uuid4()),
                tenant_id=tenant_id,
                slug=agent_id,
                name=config.name,
                kind="deterministic",
                status="active",
                is_system=True,
                system_agent_id=agent_id,
                current_version=1,
                published_version=1,
                created_by=SYSTEM_ACTOR,
                updated_by=SYSTEM_ACTOR,
                created_at=now,
                updated_at=now,
            )
            session.add(row)
            session.add(_agent_version(tenant_id, row.id, 1, config, "Agente del sistema", SYSTEM_ACTOR))
            continue
        current = await agent_config(session, row)
        if current.model_dump(mode="json") != config.model_dump(mode="json"):
            row.current_version += 1
            row.published_version = row.current_version
            row.name = config.name
            row.updated_by = SYSTEM_ACTOR
            row.updated_at = now
            note = "Actualizado con la configuración del código"
            session.add(_agent_version(tenant_id, row.id, row.current_version, config, note, SYSTEM_ACTOR))
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        return
    _SYNCED[tenant_id] = digest


def _agent_version(tenant_id: str, agent_id: str, version: int, config: AgentConfig, note: str, actor: str):
    return StudioAgentVersion(
        id=str(uuid4()),
        tenant_id=tenant_id,
        agent_id=agent_id,
        version=version,
        config=config.model_dump(mode="json"),
        note=note[:200],
        created_by=actor[:64],
        created_at=_now(),
    )


def _skill_version(tenant_id: str, skill_id: str, version: int, config: SkillConfig, note: str, actor: str):
    return StudioSkillVersion(
        id=str(uuid4()),
        tenant_id=tenant_id,
        skill_id=skill_id,
        version=version,
        config=config.model_dump(mode="json"),
        note=note[:200],
        created_by=actor[:64],
        created_at=_now(),
    )


# Agentes


async def agent_config(session: AsyncSession, agent: StudioAgent, version: int | None = None) -> AgentConfig:
    row = await session.scalar(
        select(StudioAgentVersion).where(
            StudioAgentVersion.tenant_id == agent.tenant_id,
            StudioAgentVersion.agent_id == agent.id,
            StudioAgentVersion.version == (version or agent.current_version),
        )
    )
    if row is None:
        raise StudioError(404, "version")
    return AgentConfig.model_validate(row.config)


async def list_agents(session: AsyncSession, tenant_id: str) -> list[tuple[StudioAgent, AgentConfig]]:
    rows = (
        await session.execute(
            select(StudioAgent, StudioAgentVersion)
            .join(
                StudioAgentVersion,
                (StudioAgentVersion.agent_id == StudioAgent.id)
                & (StudioAgentVersion.version == StudioAgent.current_version)
                & (StudioAgentVersion.tenant_id == StudioAgent.tenant_id),
            )
            .where(StudioAgent.tenant_id == tenant_id)
            .order_by(StudioAgent.is_system.desc(), StudioAgent.name)
        )
    ).all()
    return [(agent, AgentConfig.model_validate(version.config)) for agent, version in rows]


async def get_agent(session: AsyncSession, tenant_id: str, agent_id: str) -> StudioAgent:
    row = await session.scalar(
        select(StudioAgent).where(StudioAgent.tenant_id == tenant_id, StudioAgent.id == agent_id)
    )
    if row is None:
        raise StudioError(404, "agent")
    return row


async def _check_agent_config(
    session: AsyncSession, tenant_id: str, config: AgentConfig, library: frozenset[str] = frozenset()
) -> None:
    if config.kind not in CUSTOM_KINDS:
        raise StudioError(422, "kind")
    if len(set(config.tools)) != len(config.tools) or not set(config.tools) <= TOOL_IDS:
        raise StudioError(422, "tools")
    sources = {item.id for item in knowledge_catalog()} | library
    if len(set(config.knowledge)) != len(config.knowledge) or not set(config.knowledge) <= sources:
        raise StudioError(422, "knowledge")
    if config.model and config.model not in {item["id"] for item in model_catalog()}:
        raise StudioError(422, "model")
    slugs = [item.skill_id for item in config.skills]
    if len(set(slugs)) != len(slugs):
        raise StudioError(422, "skills")
    for ref in config.skills:
        skill = await session.scalar(
            select(StudioSkill).where(StudioSkill.tenant_id == tenant_id, StudioSkill.slug == ref.skill_id)
        )
        if skill is None or skill.status == "archived":
            raise StudioError(422, "skills")
        if ref.version is not None and ref.version > skill.current_version:
            raise StudioError(422, "skills")


async def create_agent(
    session: AsyncSession,
    tenant_id: str,
    actor: str,
    slug: str,
    config: AgentConfig,
    library: frozenset[str] = frozenset(),
) -> StudioAgent:
    await _check_agent_config(session, tenant_id, config, library)
    now = _now()
    row = StudioAgent(
        id=str(uuid4()),
        tenant_id=tenant_id,
        slug=slug,
        name=config.name,
        kind=config.kind,
        status="draft",
        is_system=False,
        system_agent_id=None,
        current_version=1,
        published_version=None,
        created_by=actor[:64],
        updated_by=actor[:64],
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    session.add(_agent_version(tenant_id, row.id, 1, config, "Creado", actor))
    await record(session, tenant_id, actor, "agent", row.id, config.name, "created")
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise StudioError(409, "slug") from exc
    return row


def _editable(agent: StudioAgent) -> None:
    if agent.is_system:
        raise StudioError(409, "system")
    if agent.status == "archived":
        raise StudioError(409, "archived")


async def update_agent(
    session: AsyncSession,
    tenant_id: str,
    actor: str,
    agent_id: str,
    base_version: int,
    config: AgentConfig,
    note: str,
    library: frozenset[str] = frozenset(),
) -> StudioAgent:
    agent = await get_agent(session, tenant_id, agent_id)
    _editable(agent)
    if base_version != agent.current_version:
        raise StudioError(409, "version")
    await _check_agent_config(session, tenant_id, config, library)
    agent.current_version += 1
    agent.name = config.name
    agent.kind = config.kind
    agent.updated_by = actor[:64]
    agent.updated_at = _now()
    session.add(_agent_version(tenant_id, agent.id, agent.current_version, config, note or "Editado", actor))
    await record(session, tenant_id, actor, "agent", agent.id, agent.name, "updated", f"v{agent.current_version}")
    await session.commit()
    return agent


async def restore_agent(
    session: AsyncSession,
    tenant_id: str,
    actor: str,
    agent_id: str,
    version: int,
    library: frozenset[str] = frozenset(),
) -> StudioAgent:
    agent = await get_agent(session, tenant_id, agent_id)
    _editable(agent)
    config = await agent_config(session, agent, version)
    return await update_agent(
        session, tenant_id, actor, agent_id, agent.current_version, config, f"Restaurada desde v{version}", library
    )


async def duplicate_agent(
    session: AsyncSession,
    tenant_id: str,
    actor: str,
    agent_id: str,
    slug: str,
    name: str,
    library: frozenset[str] = frozenset(),
) -> StudioAgent:
    source = await get_agent(session, tenant_id, agent_id)
    config = await agent_config(session, source)
    data = config.model_dump()
    data["name"] = name
    if source.is_system:
        data["kind"] = "hybrid"
        data["description"] = f"Copia de {source.name}. {config.description}"[:500]
        data["instructions"] = (
            f"# {name}\n\nParte de la configuración del agente del sistema «{source.name}».\n\n"
            "## Objetivo\n\n## Datos de entrada\n\n## Criterios\n\n## Formato de salida\n"
        )
    return await create_agent(session, tenant_id, actor, slug, AgentConfig.model_validate(data), library)


async def change_agent_status(
    session: AsyncSession,
    tenant_id: str,
    actor: str,
    agent_id: str,
    action: str,
    library: frozenset[str] = frozenset(),
) -> StudioAgent:
    agent = await get_agent(session, tenant_id, agent_id)
    if agent.is_system:
        raise StudioError(409, "system")
    if action == "publish":
        _editable(agent)
        config = await agent_config(session, agent)
        if len(config.instructions.strip()) < MIN_INSTRUCTIONS:
            raise StudioError(422, "instructions")
        await _check_agent_config(session, tenant_id, config, library)
        for ref in config.skills:
            skill = await session.scalar(
                select(StudioSkill).where(StudioSkill.tenant_id == tenant_id, StudioSkill.slug == ref.skill_id)
            )
            if skill is None or skill.status != "active":
                raise StudioError(422, "skills")
        agent.published_version = agent.current_version
        agent.status = "active"
        detail = f"v{agent.current_version}"
    elif action == "disable" and agent.status == "active":
        agent.status = "disabled"
        detail = ""
    elif action == "enable" and agent.status == "disabled":
        agent.status = "active"
        detail = ""
    elif action == "archive" and agent.status != "archived":
        agent.status = "archived"
        detail = ""
    elif action == "unarchive" and agent.status == "archived":
        agent.status = "draft" if agent.published_version is None else "disabled"
        detail = ""
    else:
        raise StudioError(409, "status")
    agent.updated_by = actor[:64]
    agent.updated_at = _now()
    await record(session, tenant_id, actor, "agent", agent.id, agent.name, action, detail)
    await session.commit()
    return agent


async def delete_agent(session: AsyncSession, tenant_id: str, actor: str, agent_id: str) -> None:
    agent = await get_agent(session, tenant_id, agent_id)
    if agent.is_system or agent.published_version is not None:
        raise StudioError(409, "published")
    await session.execute(
        delete(StudioAgentVersion).where(
            StudioAgentVersion.tenant_id == tenant_id, StudioAgentVersion.agent_id == agent.id
        )
    )
    await record(session, tenant_id, actor, "agent", agent.id, agent.name, "deleted")
    await session.delete(agent)
    await session.commit()


async def agent_versions(session: AsyncSession, tenant_id: str, agent_id: str) -> list[StudioAgentVersion]:
    agent = await get_agent(session, tenant_id, agent_id)
    return list(
        await session.scalars(
            select(StudioAgentVersion)
            .where(StudioAgentVersion.tenant_id == tenant_id, StudioAgentVersion.agent_id == agent.id)
            .order_by(StudioAgentVersion.version.desc())
            .limit(100)
        )
    )


# Skills


async def get_skill(session: AsyncSession, tenant_id: str, skill_id: str) -> StudioSkill:
    row = await session.scalar(
        select(StudioSkill).where(StudioSkill.tenant_id == tenant_id, StudioSkill.id == skill_id)
    )
    if row is None:
        raise StudioError(404, "skill")
    return row


async def skill_config(session: AsyncSession, skill: StudioSkill, version: int | None = None) -> SkillConfig:
    row = await session.scalar(
        select(StudioSkillVersion).where(
            StudioSkillVersion.tenant_id == skill.tenant_id,
            StudioSkillVersion.skill_id == skill.id,
            StudioSkillVersion.version == (version or skill.current_version),
        )
    )
    if row is None:
        raise StudioError(404, "version")
    return SkillConfig.model_validate(row.config)


async def agent_skill_texts(session: AsyncSession, tenant_id: str, config: AgentConfig) -> list[tuple[str, str]]:
    """Contenido de las skills asignadas, en la versión fijada o la vigente. Ignora las archivadas."""
    texts = []
    for ref in config.skills:
        skill = await session.scalar(
            select(StudioSkill).where(StudioSkill.tenant_id == tenant_id, StudioSkill.slug == ref.skill_id)
        )
        if skill is None or skill.status != "active":
            continue
        try:
            skill_cfg = await skill_config(session, skill, ref.version)
        except StudioError:
            continue
        texts.append((skill_cfg.name, skill_cfg.content))
    return texts


async def skill_usage(session: AsyncSession, tenant_id: str) -> dict[str, list[str]]:
    usage: dict[str, list[str]] = {}
    for agent, config in await list_agents(session, tenant_id):
        if agent.status == "archived":
            continue
        for ref in config.skills:
            usage.setdefault(ref.skill_id, []).append(agent.name)
    return usage


async def list_skills(session: AsyncSession, tenant_id: str) -> list[tuple[StudioSkill, SkillConfig]]:
    rows = (
        await session.execute(
            select(StudioSkill, StudioSkillVersion)
            .join(
                StudioSkillVersion,
                (StudioSkillVersion.skill_id == StudioSkill.id)
                & (StudioSkillVersion.version == StudioSkill.current_version)
                & (StudioSkillVersion.tenant_id == StudioSkill.tenant_id),
            )
            .where(StudioSkill.tenant_id == tenant_id)
            .order_by(StudioSkill.is_system.desc(), StudioSkill.name)
        )
    ).all()
    return [(skill, SkillConfig.model_validate(version.config)) for skill, version in rows]


async def create_skill(
    session: AsyncSession, tenant_id: str, actor: str, slug: str, config: SkillConfig
) -> StudioSkill:
    now = _now()
    row = StudioSkill(
        id=str(uuid4()),
        tenant_id=tenant_id,
        slug=slug,
        name=config.name,
        status="draft",
        is_system=False,
        current_version=1,
        created_by=actor[:64],
        updated_by=actor[:64],
        created_at=now,
        updated_at=now,
    )
    session.add(row)
    session.add(_skill_version(tenant_id, row.id, 1, config, "Creada", actor))
    await record(session, tenant_id, actor, "skill", row.id, config.name, "created")
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise StudioError(409, "slug") from exc
    return row


def _skill_editable(skill: StudioSkill) -> None:
    if skill.is_system:
        raise StudioError(409, "system")
    if skill.status == "archived":
        raise StudioError(409, "archived")


async def update_skill(
    session: AsyncSession,
    tenant_id: str,
    actor: str,
    skill_id: str,
    base_version: int,
    config: SkillConfig,
    note: str,
) -> StudioSkill:
    skill = await get_skill(session, tenant_id, skill_id)
    _skill_editable(skill)
    if base_version != skill.current_version:
        raise StudioError(409, "version")
    skill.current_version += 1
    skill.name = config.name
    skill.updated_by = actor[:64]
    skill.updated_at = _now()
    session.add(_skill_version(tenant_id, skill.id, skill.current_version, config, note or "Editada", actor))
    await record(session, tenant_id, actor, "skill", skill.id, skill.name, "updated", f"v{skill.current_version}")
    await session.commit()
    return skill


async def restore_skill(session: AsyncSession, tenant_id: str, actor: str, skill_id: str, version: int) -> StudioSkill:
    skill = await get_skill(session, tenant_id, skill_id)
    _skill_editable(skill)
    config = await skill_config(session, skill, version)
    return await update_skill(
        session, tenant_id, actor, skill_id, skill.current_version, config, f"Restaurada desde v{version}"
    )


async def change_skill_status(
    session: AsyncSession, tenant_id: str, actor: str, skill_id: str, action: str
) -> StudioSkill:
    skill = await get_skill(session, tenant_id, skill_id)
    if skill.is_system:
        raise StudioError(409, "system")
    if action == "publish" and skill.status == "draft":
        skill.status = "active"
    elif action == "archive" and skill.status != "archived":
        if (await skill_usage(session, tenant_id)).get(skill.slug):
            raise StudioError(409, "in_use")
        skill.status = "archived"
    elif action == "unarchive" and skill.status == "archived":
        skill.status = "draft"
    else:
        raise StudioError(409, "status")
    skill.updated_by = actor[:64]
    skill.updated_at = _now()
    await record(session, tenant_id, actor, "skill", skill.id, skill.name, action)
    await session.commit()
    return skill


async def delete_skill(session: AsyncSession, tenant_id: str, actor: str, skill_id: str) -> None:
    skill = await get_skill(session, tenant_id, skill_id)
    if skill.is_system or skill.status != "draft":
        raise StudioError(409, "status")
    if (await skill_usage(session, tenant_id)).get(skill.slug):
        raise StudioError(409, "in_use")
    await session.execute(
        delete(StudioSkillVersion).where(
            StudioSkillVersion.tenant_id == tenant_id, StudioSkillVersion.skill_id == skill.id
        )
    )
    await record(session, tenant_id, actor, "skill", skill.id, skill.name, "deleted")
    await session.delete(skill)
    await session.commit()


async def skill_versions(session: AsyncSession, tenant_id: str, skill_id: str) -> list[StudioSkillVersion]:
    skill = await get_skill(session, tenant_id, skill_id)
    return list(
        await session.scalars(
            select(StudioSkillVersion)
            .where(StudioSkillVersion.tenant_id == tenant_id, StudioSkillVersion.skill_id == skill.id)
            .order_by(StudioSkillVersion.version.desc())
            .limit(100)
        )
    )


# Panel


async def recent_events(session: AsyncSession, tenant_id: str, limit: int = 20) -> list[StudioEvent]:
    return list(
        await session.scalars(
            select(StudioEvent)
            .where(StudioEvent.tenant_id == tenant_id)
            .order_by(StudioEvent.created_at.desc())
            .limit(limit)
        )
    )


async def count_events(session: AsyncSession, tenant_id: str) -> int:
    return int(
        await session.scalar(select(func.count()).select_from(StudioEvent).where(StudioEvent.tenant_id == tenant_id))
        or 0
    )
