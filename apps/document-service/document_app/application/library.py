"""Pipeline de la biblioteca: extracción en segundo plano y búsqueda léxica con cita.

El procesado corre en este proceso con un límite de concurrencia. Cada transacción vuelve a fijar
el tenant porque la RLS de PostgreSQL usa una variable local a la transacción.
"""

from __future__ import annotations

import asyncio
import math
from collections import Counter
from datetime import datetime, timezone
from uuid import uuid4

from ixentia_obs import get_logger
from sqlalchemy import delete, func, literal_column, select
from sqlalchemy.ext.asyncio import AsyncSession

from document_app.application import extract as ex
from document_app.domain.library import SEARCHABLE, ExtractionReport, LibraryHit
from document_app.infrastructure.db import bind_tenant, session_factory
from document_app.infrastructure.models import LibraryChunk, LibraryDocument
from document_app.infrastructure.storage import get_object

PROCESS_TIMEOUT_S = 180
_SLOTS = asyncio.Semaphore(2)
_ACTIVE: set[str] = set()
_TASKS: set[asyncio.Task] = set()
logger = get_logger("document-service")


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def enqueue(tenant_id: str, document_id: str) -> bool:
    if document_id in _ACTIVE:
        return False
    _ACTIVE.add(document_id)
    task = asyncio.get_running_loop().create_task(_run(tenant_id, document_id))
    _TASKS.add(task)
    task.add_done_callback(_TASKS.discard)
    return True


def is_active(document_id: str) -> bool:
    return document_id in _ACTIVE


async def wait_idle() -> None:
    while _TASKS:
        await asyncio.gather(*list(_TASKS), return_exceptions=True)


async def _run(tenant_id: str, document_id: str) -> None:
    try:
        async with _SLOTS:
            await process(tenant_id, document_id)
    finally:
        _ACTIVE.discard(document_id)


async def process(tenant_id: str, document_id: str) -> str:
    factory = session_factory()
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        document = await session.scalar(
            select(LibraryDocument).where(LibraryDocument.id == document_id, LibraryDocument.tenant_id == tenant_id)
        )
        if document is None or document.status not in {"pending", "processing", "uploaded"}:
            return "skipped"
        document.status = "processing"
        document.error = ""
        document.updated_at = now()
        extension = document.extension
        content = await get_object(session, document.storage_key)
        await session.commit()
    status, error, report, chunks = "failed", "", None, []
    try:
        extraction = await asyncio.wait_for(asyncio.to_thread(ex.extract, extension, content), PROCESS_TIMEOUT_S)
        chunks = ex.chunk(extraction)
        report = ExtractionReport(
            pages=extraction.pages,
            image_only_pages=extraction.image_only_pages[:200],
            tables=extraction.tables,
            sections=len({item.section for item in chunks if item.section}),
            chunks=len(chunks),
            characters=sum(len(item.text) for item in chunks),
            warnings=extraction.warnings[:20],
        )
        if not chunks:
            status, error = "failed", "sin_texto"
        elif extraction.image_only_pages or extraction.warnings:
            status = "partial"
        else:
            status = "processed"
    except ex.Rejected as exc:
        error = f"rechazado_{exc}"[:80]
    except TimeoutError:
        error = "tiempo_agotado"
    except Exception:
        logger.exception("procesado de biblioteca fallido", extra={"document_id": document_id})
        error = "error_interno"
    async with factory() as session:
        await bind_tenant(session, tenant_id)
        document = await session.scalar(
            select(LibraryDocument).where(LibraryDocument.id == document_id, LibraryDocument.tenant_id == tenant_id)
        )
        if document is None or document.status == "archived":
            return "skipped"
        await session.execute(
            delete(LibraryChunk).where(LibraryChunk.tenant_id == tenant_id, LibraryChunk.document_id == document_id)
        )
        if status != "failed":
            for item in chunks:
                session.add(
                    LibraryChunk(
                        id=str(uuid4()),
                        tenant_id=tenant_id,
                        document_id=document_id,
                        ordinal=item.ordinal,
                        kind=item.kind,
                        section=item.section,
                        page_start=item.page_start,
                        page_end=item.page_end,
                        text=item.text,
                    )
                )
        document.status = status
        document.error = error
        document.report = report.model_dump() if report else None
        document.processed_at = now()
        document.updated_at = now()
        await session.commit()
    return status


def citation(title: str, section: str, page_start: int, page_end: int) -> str:
    pages = f"Página {page_start}" if page_start == page_end else f"Páginas {page_start}-{page_end}"
    return f"Fuente: {title} — {section or 'Sin apartado'} — {pages}"


async def search(
    session: AsyncSession,
    tenant_id: str,
    query: str,
    *,
    knowledge_type: str | None = None,
    document_ids: list[str] | None = None,
    limit: int = 8,
) -> list[LibraryHit]:
    if not ex.terms(query):
        return []
    base = (
        select(LibraryChunk, LibraryDocument)
        .join(LibraryDocument, LibraryDocument.id == LibraryChunk.document_id)
        .where(
            LibraryChunk.tenant_id == tenant_id,
            LibraryDocument.tenant_id == tenant_id,
            LibraryDocument.status.in_(SEARCHABLE),
        )
    )
    if knowledge_type:
        base = base.where(LibraryDocument.knowledge_type == knowledge_type)
    if document_ids is not None:
        if not document_ids:
            return []
        base = base.where(LibraryDocument.id.in_(document_ids))
    if session.get_bind().dialect.name == "postgresql":
        tsquery = func.websearch_to_tsquery("spanish", query)
        tsv = literal_column("library_chunks.tsv")
        score = func.ts_rank_cd(tsv, tsquery)
        rows = (
            await session.execute(
                base.add_columns(score).where(tsv.op("@@")(tsquery)).order_by(score.desc()).limit(limit)
            )
        ).all()
        scored = [(chunk, document, float(value)) for chunk, document, value in rows]
    else:
        scored = _score((await session.execute(base)).all(), query)[:limit]
    return [
        LibraryHit(
            document_id=document.id,
            title=document.title,
            knowledge_type=document.knowledge_type,
            edition=str(document.meta.get("edition", "")),
            section=chunk.section,
            page_start=chunk.page_start,
            page_end=chunk.page_end,
            kind=chunk.kind,
            excerpt=ex.excerpt(chunk.text, query),
            score=round(value, 4),
            citation=citation(document.title, chunk.section, chunk.page_start, chunk.page_end),
        )
        for chunk, document, value in scored
    ]


def _score(rows, query: str):  # type: ignore[no-untyped-def]
    wanted = set(ex.terms(query))
    results = []
    for chunk, document in rows:
        counts = Counter(ex.terms(f"{chunk.section} {chunk.text}"))
        matched = sum(counts[term] for term in wanted)
        if matched:
            coverage = sum(1 for term in wanted if counts[term]) / len(wanted)
            results.append((chunk, document, coverage + matched / math.sqrt(sum(counts.values()) or 1)))
    return sorted(results, key=lambda item: item[2], reverse=True)
