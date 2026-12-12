from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from ixentia_obs import get_logger
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agent_app.application import records
from agent_app.application.runtime import AgentRuntime, SkillRepository, ToolRegistry, new_run_id, provider_from_env
from agent_app.domain import validation as rules
from agent_app.infrastructure.db import get_session
from agent_app.infrastructure.models import AgentReview, AgentRun, AgentValidation

router = APIRouter()
SKILLS = SkillRepository()
LOG = get_logger("agent-service")
REVIEWERS = {"admin", "reviewer"}


class RunIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent_id: str = Field(min_length=3, max_length=80)
    prompt: str = Field(min_length=1, max_length=8000)
    tool: str | None = Field(default=None, max_length=80)
    approval_id: str | None = Field(default=None, max_length=36)
    project_id: str | None = Field(default=None, min_length=36, max_length=36)


class RunOut(BaseModel):
    id: str
    agent_id: str
    output: dict
    project_id: str | None = None
    created_at: datetime | None = None


class DepartmentOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent_id: str
    phase: int
    requires: list[str]


class ValidationOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: str
    agent_id: str
    run_id: str
    status: str
    reviewer_id: str | None
    comment: str | None
    updated_at: datetime


class ReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: str = Field(pattern="^(approved|rejected)$")
    comment: str = Field(default="", max_length=500)


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _run_out(row: AgentRun) -> RunOut:
    return RunOut(
        id=row.id, agent_id=row.agent_id, output=row.output, project_id=row.project_id, created_at=row.created_at
    )


def _validation_out(row: AgentValidation) -> ValidationOut:
    return ValidationOut(
        project_id=row.project_id,
        agent_id=row.agent_id,
        run_id=row.run_id,
        status=row.status,
        reviewer_id=row.reviewer_id,
        comment=row.comment,
        updated_at=row.updated_at,
    )


@router.get("/api/v1/skills")
async def skills(request: Request) -> dict[str, list[str]]:
    _principal(request)
    return {"skills": SKILLS.list_ids()}


@router.get("/api/v1/agents/departments", response_model=list[DepartmentOut])
async def departments(request: Request) -> list[DepartmentOut]:
    _principal(request)
    return [
        DepartmentOut(agent_id=item.agent_id, phase=item.phase, requires=list(item.requires))
        for item in rules.DEPARTMENTS
    ]


@router.post("/api/v1/agents/runs", response_model=RunOut, status_code=201)
async def create_run(body: RunIn, request: Request, session: AsyncSession = Depends(get_session)) -> RunOut:
    principal = _principal(request)
    tenant_id = str(principal["tenant_id"])
    if body.project_id is not None and body.agent_id not in rules.BY_ID:
        raise HTTPException(status_code=404, detail="No encontrado")
    runtime = AgentRuntime(SKILLS, ToolRegistry(), provider_from_env())
    try:
        output = runtime.run(body.agent_id, body.prompt, approval_id=body.approval_id, tool=body.tool)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="No encontrado") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="Prohibido") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Datos no validos") from exc
    now = _now()
    run = AgentRun(
        id=new_run_id(),
        tenant_id=tenant_id,
        agent_id=body.agent_id,
        actor_id=str(principal["sub"]),
        project_id=body.project_id,
        output=output.model_dump(mode="json"),
        created_at=now,
    )
    session.add(run)
    if body.project_id is not None:
        await records.register_run(session, tenant_id, body.project_id, body.agent_id, run.id, now)
    await session.commit()
    return _run_out(run)


@router.get("/api/v1/agents/runs", response_model=list[RunOut])
async def list_runs(
    request: Request,
    project_id: str | None = Query(default=None, min_length=36, max_length=36),
    session: AsyncSession = Depends(get_session),
) -> list[RunOut]:
    principal = _principal(request)
    query = select(AgentRun).where(AgentRun.tenant_id == principal["tenant_id"])
    if project_id is not None:
        query = query.where(AgentRun.project_id == project_id)
    rows = (await session.scalars(query.order_by(AgentRun.created_at.desc()).limit(100))).all()
    return [_run_out(row) for row in rows]


@router.get("/api/v1/agents/runs/{run_id}", response_model=RunOut)
async def get_run(run_id: str, request: Request, session: AsyncSession = Depends(get_session)) -> RunOut:
    principal = _principal(request)
    run = await session.scalar(
        select(AgentRun).where(AgentRun.id == run_id, AgentRun.tenant_id == principal["tenant_id"])
    )
    if run is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    return _run_out(run)


@router.get("/api/v1/agents/validations", response_model=list[ValidationOut])
async def list_validations(
    request: Request,
    project_id: str | None = Query(default=None, min_length=36, max_length=36),
    session: AsyncSession = Depends(get_session),
) -> list[ValidationOut]:
    principal = _principal(request)
    query = select(AgentValidation).where(AgentValidation.tenant_id == principal["tenant_id"])
    if project_id is not None:
        query = query.where(AgentValidation.project_id == project_id)
    rows = (await session.scalars(query)).all()
    return [_validation_out(row) for row in rows]


@router.post("/api/v1/agents/validations/{project_id}/{agent_id}/review", response_model=ValidationOut)
async def review(
    body: ReviewIn,
    request: Request,
    project_id: str = Path(min_length=36, max_length=36),
    agent_id: str = Path(min_length=3, max_length=80),
    session: AsyncSession = Depends(get_session),
) -> ValidationOut:
    principal = _principal(request)
    if principal.get("role") not in REVIEWERS:
        raise HTTPException(status_code=403, detail="Prohibido")
    if agent_id not in rules.BY_ID:
        raise HTTPException(status_code=404, detail="No encontrado")
    tenant_id = str(principal["tenant_id"])
    rows = await records.project_rows(session, tenant_id, project_id)
    row = rows.get(agent_id)
    if row is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    if row.status != rules.PENDING:
        raise HTTPException(status_code=409, detail="Conflicto")
    statuses = {name: item.status for name, item in rows.items()}
    if body.decision == rules.APPROVED and rules.blockers(agent_id, statuses):
        raise HTTPException(status_code=409, detail="Conflicto")
    now = _now()
    comment = body.comment.strip() or None
    row.status = body.decision
    row.reviewer_id = str(principal["sub"])
    row.comment = comment
    row.updated_at = now
    if body.decision == rules.REJECTED:
        records.invalidate_downstream(rows, agent_id, now)
    session.add(
        AgentReview(
            id=str(uuid4()),
            tenant_id=tenant_id,
            project_id=project_id,
            agent_id=agent_id,
            run_id=row.run_id,
            decision=body.decision,
            actor_id=str(principal["sub"]),
            comment=comment,
            created_at=now,
        )
    )
    await session.commit()
    LOG.info("agent.review %s %s", agent_id, body.decision)
    return _validation_out(row)
