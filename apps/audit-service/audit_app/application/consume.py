"""Consumo idempotente de audit.action.recorded."""

from __future__ import annotations

from datetime import datetime

from ixentia_sdk.events import EventEnvelope
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from audit_app.infrastructure.models import AuditEvent


async def consume_event(session: AsyncSession, raw: dict) -> bool:
    envelope = EventEnvelope.model_validate(raw)
    if envelope.event_type != "audit.action.recorded":
        return False
    occurred = envelope.occurred_at
    if occurred.tzinfo is not None:
        occurred = occurred.replace(tzinfo=None)
    session.add(
        AuditEvent(
            id=str(envelope.event_id),
            event_id=str(envelope.event_id),
            tenant_id=str(envelope.tenant_id),
            event_type=envelope.event_type,
            actor_id=envelope.actor_id,
            payload=envelope.payload,
            occurred_at=occurred,
        )
    )
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        return False
    return True


def parse_occurred(value: datetime) -> datetime:
    return value.replace(tzinfo=None) if value.tzinfo else value
