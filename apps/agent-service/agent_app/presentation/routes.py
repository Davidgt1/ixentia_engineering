from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agent_app.application.runtime import AgentRuntime, SkillRepository, ToolRegistry, new_run_id, provider_from_env
from agent_app.infrastructure.db import get_session
from agent_app.infrastructure.models import AgentRun

router = APIRouter()
SKILLS = SkillRepository()


class RunIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent_id: str = Field(min_length=3, max_length=80)
    prompt: str = Field(min_length=1, max_length=8000)
    tool: str | None = Field(default=None, max_length=80)
    approval_id: str | None = Field(default=None, max_length=36)


class RunOut(BaseModel):
    id: str
    agent_id: str
    output: dict


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


@router.get("/api/v1/skills")
async def skills(request: Request) -> dict[str, list[str]]:
    _principal(request)
    return {"skills": SKILLS.list_ids()}


@router.post("/api/v1/agents/runs", response_model=RunOut, status_code=201)
async def create_run(body: RunIn, request: Request, session: AsyncSession = Depends(get_session)) -> RunOut:
    principal = _principal(request)
    runtime = AgentRuntime(SKILLS, ToolRegistry(), provider_from_env())
    try:
        output = runtime.run(body.agent_id, body.prompt, approval_id=body.approval_id, tool=body.tool)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="No encontrado") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="Prohibido") from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Datos no validos") from exc
    run = AgentRun(
        id=new_run_id(),
        tenant_id=str(principal["tenant_id"]),
        agent_id=body.agent_id,
        actor_id=str(principal["sub"]),
        output=output.model_dump(mode="json"),
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    session.add(run)
    await session.commit()
    return RunOut(id=run.id, agent_id=run.agent_id, output=run.output)


@router.get("/api/v1/agents/runs/{run_id}", response_model=RunOut)
async def get_run(run_id: str, request: Request, session: AsyncSession = Depends(get_session)) -> RunOut:
    principal = _principal(request)
    run = await session.scalar(
        select(AgentRun).where(AgentRun.id == run_id, AgentRun.tenant_id == principal["tenant_id"])
    )
    if run is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    return RunOut(id=run.id, agent_id=run.agent_id, output=run.output)
