from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from notification_app.infrastructure.store import Notification, get_session

router = APIRouter()


class NoticeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=300)


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


@router.post("/api/v1/notifications", status_code=201)
async def create_notice(body: NoticeIn, request: Request, session: AsyncSession = Depends(get_session)) -> dict:
    principal = _principal(request)
    row = Notification(
        id=str(uuid4()),
        tenant_id=str(principal["tenant_id"]),
        user_id=str(principal["sub"]),
        message=body.message,
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    session.add(row)
    await session.commit()
    return {"id": row.id}


@router.get("/api/v1/notifications")
async def list_notices(request: Request, session: AsyncSession = Depends(get_session)) -> dict:
    principal = _principal(request)
    rows = (
        await session.scalars(select(Notification).where(Notification.tenant_id == principal["tenant_id"]))
    ).all()
    return {"items": [{"id": row.id, "message": row.message} for row in rows]}
