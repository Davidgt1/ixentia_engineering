from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quality_app.infrastructure.store import Approval, Requirement, get_session

router = APIRouter()


class RequirementIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: str = Field(min_length=36, max_length=36)
    code: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1, max_length=500)


class RequirementOut(RequirementIn):
    id: str
    status: str


class ApprovalIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    requirement_id: str = Field(min_length=36, max_length=36)
    decision: str = Field(pattern="^(approved|rejected)$")


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


def _writer(principal: dict) -> None:
    if principal.get("role") not in {"admin", "engineer", "reviewer"}:
        raise HTTPException(status_code=403, detail="Prohibido")


@router.post("/api/v1/requirements", response_model=RequirementOut, status_code=201)
async def create_requirement(
    body: RequirementIn, request: Request, session: AsyncSession = Depends(get_session)
) -> RequirementOut:
    principal = _principal(request)
    _writer(principal)
    row = Requirement(
        id=str(uuid4()),
        tenant_id=str(principal["tenant_id"]),
        project_id=body.project_id,
        code=body.code,
        description=body.description,
        status="open",
    )
    session.add(row)
    await session.commit()
    return RequirementOut(id=row.id, status=row.status, **body.model_dump())


@router.get("/api/v1/requirements/{requirement_id}", response_model=RequirementOut)
async def get_requirement(
    requirement_id: str, request: Request, session: AsyncSession = Depends(get_session)
) -> RequirementOut:
    principal = _principal(request)
    row = await session.scalar(
        select(Requirement).where(Requirement.id == requirement_id, Requirement.tenant_id == principal["tenant_id"])
    )
    if row is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    return RequirementOut(
        id=row.id, project_id=row.project_id, code=row.code, description=row.description, status=row.status
    )


@router.post("/api/v1/approvals", status_code=201)
async def create_approval(body: ApprovalIn, request: Request, session: AsyncSession = Depends(get_session)) -> dict:
    principal = _principal(request)
    if principal.get("role") not in {"admin", "reviewer"}:
        raise HTTPException(status_code=403, detail="Prohibido")
    requirement = await session.scalar(
        select(Requirement).where(
            Requirement.id == body.requirement_id, Requirement.tenant_id == principal["tenant_id"]
        )
    )
    if requirement is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    row = Approval(
        id=str(uuid4()),
        tenant_id=str(principal["tenant_id"]),
        requirement_id=requirement.id,
        decision=body.decision,
        actor_id=str(principal["sub"]),
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    requirement.status = body.decision
    session.add(row)
    await session.commit()
    return {"id": row.id, "decision": row.decision}
