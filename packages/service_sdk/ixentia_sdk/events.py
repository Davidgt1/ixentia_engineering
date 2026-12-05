"""Sobre de evento compartido. El payload lo valida el consumidor."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EventEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID
    event_type: str = Field(pattern=r"^[a-z0-9]+(\.[a-z0-9_]+){1,}$", max_length=120)
    event_version: int = Field(ge=1, le=100)
    occurred_at: datetime
    tenant_id: UUID
    actor_id: str = Field(min_length=1, max_length=64)
    correlation_id: UUID
    producer: str = Field(min_length=1, max_length=64)
    payload: dict[str, Any]
