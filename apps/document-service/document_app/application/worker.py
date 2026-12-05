"""Extraccion, embedding y evento processed/failed."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from ixentia_parsers import chunk_text, embed_text, extract_text
from ixentia_sdk.events import EventEnvelope
from ixentia_sdk.outbox import OutboxMessage
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from document_app.infrastructure.models import Document, DocumentChunk
from document_app.infrastructure.storage import get_object


async def process_document(session: AsyncSession, document_id: str) -> str:
    document = await session.get(Document, document_id)
    if document is None:
        return "missing"
    try:
        content = await get_object(session, document.storage_key)
        pages = extract_text(document.extension, content)
        chunks = chunk_text(pages)
        for page, text in chunks:
            session.add(
                DocumentChunk(
                    id=str(uuid4()),
                    tenant_id=document.tenant_id,
                    document_id=document.id,
                    page=page,
                    text=text,
                    embedding=embed_text(text),
                )
            )
        document.status = "processed"
        event_type = "document.document.processed"
    except Exception:
        document.status = "failed"
        event_type = "document.document.failed"
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    envelope = EventEnvelope(
        event_id=uuid4(),
        event_type=event_type,
        event_version=1,
        occurred_at=now,
        tenant_id=document.tenant_id,
        actor_id=document.created_by,
        correlation_id=uuid4(),
        producer="document-service",
        payload={"document_id": document.id, "status": document.status},
    )
    session.add(
        OutboxMessage(
            id=str(envelope.event_id),
            event_type=envelope.event_type,
            body=envelope.model_dump(mode="json"),
            created_at=now,
            published_at=None,
        )
    )
    await session.commit()
    return document.status


async def search_chunks(session: AsyncSession, tenant_id: str, query: str) -> list[DocumentChunk]:
    rows = (await session.scalars(select(DocumentChunk).where(DocumentChunk.tenant_id == tenant_id))).all()
    if not query.strip():
        return list(rows)
    needle = query.lower()
    return [row for row in rows if needle in row.text.lower()]
