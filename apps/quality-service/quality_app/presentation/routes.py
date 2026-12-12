from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from quality_app.infrastructure.store import Approval, Change, Issue, Requirement, get_session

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


@router.get("/api/v1/requirements", response_model=list[RequirementOut])
async def list_requirements(request: Request, session: AsyncSession = Depends(get_session)) -> list[RequirementOut]:
    principal = _principal(request)
    rows = (
        await session.scalars(select(Requirement).where(Requirement.tenant_id == principal["tenant_id"]))
    ).all()
    return [
        RequirementOut(
            id=row.id,
            project_id=row.project_id,
            code=row.code,
            description=row.description,
            status=row.status,
        )
        for row in rows
    ]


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


class IssueIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: str = Field(min_length=36, max_length=36)
    description: str = Field(min_length=1, max_length=500)
    severity: str = Field(pattern="^(low|medium|high)$")


class ChangeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: str = Field(min_length=36, max_length=36)
    description: str = Field(min_length=1, max_length=500)
    old_revision: str = Field(min_length=1, max_length=20)
    new_revision: str = Field(min_length=1, max_length=20)


class IssueOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    project_id: str
    description: str
    severity: str
    status: str


class ChangeOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    project_id: str
    description: str
    old_revision: str
    new_revision: str
    impact_level: str


@router.post("/api/v1/issues", status_code=201)
async def create_issue(body: IssueIn, request: Request, session: AsyncSession = Depends(get_session)) -> dict:
    principal = _principal(request)
    _writer(principal)
    row = Issue(
        id=str(uuid4()),
        tenant_id=str(principal["tenant_id"]),
        project_id=body.project_id,
        description=body.description,
        severity=body.severity,
        status="OPEN",
    )
    session.add(row)
    await session.commit()
    return {"id": row.id, "status": row.status}


@router.get("/api/v1/issues", response_model=list[IssueOut])
async def list_issues(request: Request, session: AsyncSession = Depends(get_session)) -> list[IssueOut]:
    principal = _principal(request)
    rows = (await session.scalars(select(Issue).where(Issue.tenant_id == principal["tenant_id"]))).all()
    return [
        IssueOut(
            id=row.id,
            project_id=row.project_id,
            description=row.description,
            severity=row.severity,
            status=row.status,
        )
        for row in rows
    ]


@router.post("/api/v1/changes", status_code=201)
async def create_change(body: ChangeIn, request: Request, session: AsyncSession = Depends(get_session)) -> dict:
    principal = _principal(request)
    _writer(principal)
    level = "high" if body.old_revision != body.new_revision else "low"
    row = Change(
        id=str(uuid4()),
        tenant_id=str(principal["tenant_id"]),
        project_id=body.project_id,
        description=body.description,
        old_revision=body.old_revision,
        new_revision=body.new_revision,
        impact_level=level,
    )
    session.add(row)
    await session.commit()
    return {"id": row.id, "impact_level": row.impact_level, "diff": f"{body.old_revision}->{body.new_revision}"}


@router.get("/api/v1/changes", response_model=list[ChangeOut])
async def list_changes(request: Request, session: AsyncSession = Depends(get_session)) -> list[ChangeOut]:
    principal = _principal(request)
    rows = (await session.scalars(select(Change).where(Change.tenant_id == principal["tenant_id"]))).all()
    return [
        ChangeOut(
            id=row.id,
            project_id=row.project_id,
            description=row.description,
            old_revision=row.old_revision,
            new_revision=row.new_revision,
            impact_level=row.impact_level,
        )
        for row in rows
    ]


@router.get("/api/v1/quality/dashboard")
async def dashboard(request: Request, session: AsyncSession = Depends(get_session)) -> dict:
    principal = _principal(request)
    tenant_id = str(principal["tenant_id"])
    requirements = (await session.scalars(select(Requirement).where(Requirement.tenant_id == tenant_id))).all()
    issues = (await session.scalars(select(Issue).where(Issue.tenant_id == tenant_id))).all()
    return {
        "requirements": len(requirements),
        "open_issues": len([item for item in issues if item.status == "OPEN"]),
        "matrix": [{"requirement_id": item.id, "status": item.status, "evidence": []} for item in requirements],
    }
