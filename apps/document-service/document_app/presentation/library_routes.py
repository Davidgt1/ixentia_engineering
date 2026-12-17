"""Biblioteca de conocimiento: subida, estado, fragmentos y búsqueda con cita."""

from __future__ import annotations

import hashlib
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Path, Query, Request, Response, UploadFile
from pydantic import ValidationError
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from document_app.application import extract as ex
from document_app.application import library
from document_app.domain.library import (
    KNOWLEDGE_TYPES,
    ExtractionReport,
    LibraryChunkOut,
    LibraryDocumentOut,
    LibraryHit,
    LibraryMetadata,
    LibraryStats,
)
from document_app.infrastructure.db import bind_tenant, get_session
from document_app.infrastructure.models import LibraryChunk, LibraryDocument
from document_app.infrastructure.storage import delete_object, put_object

router = APIRouter(prefix="/api/v1/documents/library")
UUID = {"min_length": 36, "max_length": 36, "pattern": r"^[0-9a-f\-]{36}$"}
READERS = {"admin", "reviewer", "engineer", "viewer"}
STALE_AFTER_S = 300


def _principal(request: Request, admin: bool = False) -> tuple[str, str]:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict) or not user.get("tenant_id") or not user.get("sub"):
        raise HTTPException(status_code=401, detail="No autorizado")
    role = str(user.get("role", ""))
    if role not in READERS or (admin and role != "admin"):
        raise HTTPException(status_code=403, detail="Prohibido")
    return str(user["tenant_id"]), str(user["sub"])


def _out(row: LibraryDocument) -> LibraryDocumentOut:
    return LibraryDocumentOut(
        id=row.id,
        title=row.title,
        knowledge_type=row.knowledge_type,
        original_name=row.original_name,
        extension=row.extension,
        size_bytes=row.size_bytes,
        sha256=row.sha256,
        status=row.status,
        version=row.version,
        replaces_id=row.replaces_id,
        metadata=LibraryMetadata.model_validate(row.meta),
        report=ExtractionReport.model_validate(row.report) if row.report else None,
        error=row.error,
        created_at=row.created_at.isoformat(),
        processed_at=row.processed_at.isoformat() if row.processed_at else None,
    )


async def _get(session: AsyncSession, tenant_id: str, document_id: str) -> LibraryDocument:
    row = await session.scalar(
        select(LibraryDocument).where(LibraryDocument.id == document_id, LibraryDocument.tenant_id == tenant_id)
    )
    if row is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    return row


def _resume_stale(tenant_id: str, rows: list[LibraryDocument]) -> None:
    for row in rows:
        if row.status in {"pending", "processing"} and not library.is_active(row.id):
            if (library.now() - row.updated_at).total_seconds() > STALE_AFTER_S or row.status == "pending":
                library.enqueue(tenant_id, row.id)


@router.get("", response_model=list[LibraryDocumentOut])
async def list_documents(
    request: Request,
    knowledge_type: str | None = Query(default=None, max_length=40),
    status: str | None = Query(default=None, max_length=20),
    session: AsyncSession = Depends(get_session),
) -> list[LibraryDocumentOut]:
    tenant_id, _ = _principal(request)
    await bind_tenant(session, tenant_id)
    query = select(LibraryDocument).where(LibraryDocument.tenant_id == tenant_id)
    if knowledge_type:
        query = query.where(LibraryDocument.knowledge_type == knowledge_type)
    if status:
        query = query.where(LibraryDocument.status == status)
    rows = list((await session.scalars(query.order_by(LibraryDocument.created_at.desc()).limit(500))).all())
    _resume_stale(tenant_id, rows)
    return [_out(row) for row in rows]


@router.get("/stats", response_model=LibraryStats)
async def stats(request: Request, session: AsyncSession = Depends(get_session)) -> LibraryStats:
    tenant_id, _ = _principal(request)
    await bind_tenant(session, tenant_id)
    rows = (
        await session.execute(
            select(LibraryDocument.status, LibraryDocument.knowledge_type, func.count())
            .where(LibraryDocument.tenant_id == tenant_id)
            .group_by(LibraryDocument.status, LibraryDocument.knowledge_type)
        )
    ).all()
    by_status: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for status_value, kind, count in rows:
        by_status[status_value] = by_status.get(status_value, 0) + count
        by_type[kind] = by_type.get(kind, 0) + count
    chunks = await session.scalar(
        select(func.count()).select_from(LibraryChunk).where(LibraryChunk.tenant_id == tenant_id)
    )
    return LibraryStats(documents=sum(by_status.values()), by_status=by_status, by_type=by_type, chunks=chunks or 0)


@router.get("/search", response_model=list[LibraryHit])
async def search(
    request: Request,
    q: str = Query(min_length=2, max_length=300),
    knowledge_type: str | None = Query(default=None, max_length=40),
    document_id: list[str] | None = Query(default=None, max_length=20),
    limit: int = Query(default=8, ge=1, le=20),
    session: AsyncSession = Depends(get_session),
) -> list[LibraryHit]:
    tenant_id, _ = _principal(request)
    if knowledge_type and knowledge_type not in KNOWLEDGE_TYPES:
        raise HTTPException(status_code=422, detail="Datos no validos")
    if document_id and any(len(item) != 36 for item in document_id):
        raise HTTPException(status_code=422, detail="Datos no validos")
    await bind_tenant(session, tenant_id)
    return await library.search(
        session, tenant_id, q, knowledge_type=knowledge_type, document_ids=document_id, limit=limit
    )


@router.post("", response_model=LibraryDocumentOut, status_code=202)
async def upload(
    request: Request,
    file: UploadFile = File(),
    title: str = Form(min_length=3, max_length=160),
    knowledge_type: str = Form(max_length=40),
    source: str = Form(default="", max_length=160),
    edition: str = Form(default="", max_length=80),
    description: str = Form(default="", max_length=500),
    tags: str = Form(default="", max_length=330),
    replaces_id: str = Form(default="", max_length=36),
    session: AsyncSession = Depends(get_session),
) -> LibraryDocumentOut:
    tenant_id, actor = _principal(request, admin=True)
    try:
        meta = LibraryMetadata(
            title=title,
            knowledge_type=knowledge_type,  # type: ignore[arg-type]
            source=source,
            edition=edition,
            description=description,
            tags=[item.strip() for item in tags.split(",") if item.strip()],
        )
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail="Datos no validos") from exc
    content = await file.read(ex.MAX_BYTES + 1)
    try:
        extension = ex.inspect_library_upload(file.filename or "", content)
    except ex.Rejected as exc:
        raise HTTPException(status_code=422, detail="Fichero no aceptado") from exc
    await bind_tenant(session, tenant_id)
    digest = hashlib.sha256(content).hexdigest()
    duplicate = await session.scalar(
        select(LibraryDocument.id).where(
            LibraryDocument.tenant_id == tenant_id,
            LibraryDocument.sha256 == digest,
            LibraryDocument.status != "archived",
        )
    )
    if duplicate is not None:
        raise HTTPException(status_code=409, detail="Documento duplicado")
    version, previous = 1, None
    if replaces_id:
        previous = await _get(session, tenant_id, replaces_id)
        version = previous.version + 1
    storage_key = f"library/{tenant_id}/{uuid4().hex}.{extension}"
    await put_object(session, storage_key, content)
    moment = library.now()
    row = LibraryDocument(
        id=str(uuid4()),
        tenant_id=tenant_id,
        title=meta.title,
        knowledge_type=meta.knowledge_type,
        original_name=(file.filename or "documento").strip()[:255],
        extension=extension,
        size_bytes=len(content),
        sha256=digest,
        storage_key=storage_key,
        status="pending",
        version=version,
        replaces_id=previous.id if previous else None,
        meta=meta.model_dump(mode="json"),
        report=None,
        error="",
        created_by=actor[:64],
        created_at=moment,
        updated_at=moment,
    )
    session.add(row)
    if previous is not None and previous.status != "archived":
        previous.status = "archived"
        previous.updated_at = moment
    await session.commit()
    library.enqueue(tenant_id, row.id)
    return _out(row)


@router.get("/{document_id}", response_model=LibraryDocumentOut)
async def get_document(
    request: Request, document_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> LibraryDocumentOut:
    tenant_id, _ = _principal(request)
    await bind_tenant(session, tenant_id)
    return _out(await _get(session, tenant_id, document_id))


@router.get("/{document_id}/chunks", response_model=list[LibraryChunkOut])
async def document_chunks(
    request: Request,
    document_id: str = Path(**UUID),
    offset: int = Query(default=0, ge=0, le=100_000),
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
) -> list[LibraryChunkOut]:
    tenant_id, _ = _principal(request)
    await bind_tenant(session, tenant_id)
    await _get(session, tenant_id, document_id)
    rows = await session.scalars(
        select(LibraryChunk)
        .where(LibraryChunk.tenant_id == tenant_id, LibraryChunk.document_id == document_id)
        .order_by(LibraryChunk.ordinal)
        .offset(offset)
        .limit(limit)
    )
    return [
        LibraryChunkOut(
            ordinal=row.ordinal,
            kind=row.kind,
            section=row.section,
            page_start=row.page_start,
            page_end=row.page_end,
            text=row.text,
        )
        for row in rows
    ]


@router.post("/{document_id}/reprocess", response_model=LibraryDocumentOut, status_code=202)
async def reprocess(
    request: Request, document_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> LibraryDocumentOut:
    tenant_id, _ = _principal(request, admin=True)
    await bind_tenant(session, tenant_id)
    row = await _get(session, tenant_id, document_id)
    if row.status == "archived" or library.is_active(row.id):
        raise HTTPException(status_code=409, detail="Conflicto")
    row.status = "pending"
    row.updated_at = library.now()
    await session.commit()
    library.enqueue(tenant_id, row.id)
    return _out(row)


@router.post("/{document_id}/archive", response_model=LibraryDocumentOut)
async def archive(
    request: Request, document_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> LibraryDocumentOut:
    tenant_id, _ = _principal(request, admin=True)
    await bind_tenant(session, tenant_id)
    row = await _get(session, tenant_id, document_id)
    if row.status == "archived" or library.is_active(row.id):
        raise HTTPException(status_code=409, detail="Conflicto")
    row.status = "archived"
    row.updated_at = library.now()
    await session.commit()
    return _out(row)


@router.post("/{document_id}/unarchive", response_model=LibraryDocumentOut, status_code=202)
async def unarchive(
    request: Request, document_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> LibraryDocumentOut:
    tenant_id, _ = _principal(request, admin=True)
    await bind_tenant(session, tenant_id)
    row = await _get(session, tenant_id, document_id)
    if row.status != "archived":
        raise HTTPException(status_code=409, detail="Conflicto")
    row.status = "pending"
    row.updated_at = library.now()
    await session.commit()
    library.enqueue(tenant_id, row.id)
    return _out(row)


@router.delete("/{document_id}", status_code=204)
async def remove(
    request: Request, document_id: str = Path(**UUID), session: AsyncSession = Depends(get_session)
) -> Response:
    tenant_id, _ = _principal(request, admin=True)
    await bind_tenant(session, tenant_id)
    row = await _get(session, tenant_id, document_id)
    if library.is_active(row.id):
        raise HTTPException(status_code=409, detail="Conflicto")
    await session.execute(
        delete(LibraryChunk).where(LibraryChunk.tenant_id == tenant_id, LibraryChunk.document_id == row.id)
    )
    await delete_object(session, row.storage_key)
    await session.delete(row)
    await session.commit()
    return Response(status_code=204)
