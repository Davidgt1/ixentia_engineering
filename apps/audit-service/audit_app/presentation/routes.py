from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from audit_app.infrastructure.db import get_session
from audit_app.infrastructure.models import AuditEvent

router = APIRouter()


class AuditOut(BaseModel):
    event_id: str
    event_type: str
    actor_id: str
    payload: dict


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


@router.get("/api/v1/audit/events", response_model=list[AuditOut])
async def events(request: Request, session: AsyncSession = Depends(get_session)) -> list[AuditOut]:
    principal = _principal(request)
    if principal.get("role") not in {"admin", "reviewer"}:
        raise HTTPException(status_code=403, detail="Prohibido")
    rows = (
        await session.scalars(select(AuditEvent).where(AuditEvent.tenant_id == principal["tenant_id"]))
    ).all()
    return [
        AuditOut(event_id=row.event_id, event_type=row.event_type, actor_id=row.actor_id, payload=row.payload)
        for row in rows
    ]
