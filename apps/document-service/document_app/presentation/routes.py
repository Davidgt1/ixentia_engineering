from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from ixentia_parsers import FileRejected, inspect_upload
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from document_app.application.worker import process_document, search_chunks
from document_app.infrastructure.db import bind_tenant, get_session
from document_app.infrastructure.models import Document
from document_app.infrastructure.storage import put_object

router = APIRouter()


class DocumentOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    project_id: str
    original_name: str
    revision: int
    status: str
    sha256: str


class ChunkOut(BaseModel):
    document_id: str
    page: int
    text: str


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


def _out(document: Document) -> DocumentOut:
    return DocumentOut(
        id=document.id,
        project_id=document.project_id,
        original_name=document.original_name,
        revision=document.revision,
        status=document.status,
        sha256=document.sha256,
    )


@router.get("/api/v1/documents", response_model=list[DocumentOut])
async def list_documents(
    request: Request, project_id: str = "", session: AsyncSession = Depends(get_session)
) -> list[DocumentOut]:
    principal = _principal(request)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    query = select(Document).where(Document.tenant_id == tenant_id)
    if project_id:
        query = query.where(Document.project_id == project_id)
    rows = (await session.scalars(query)).all()
    return [_out(row) for row in rows]


@router.post("/api/v1/documents", response_model=DocumentOut, status_code=201)
async def upload(
    request: Request,
    project_id: str = Form(min_length=36, max_length=36),
    upload: UploadFile = File(),
    session: AsyncSession = Depends(get_session),
) -> DocumentOut:
    principal = _principal(request)
    if principal.get("role") == "viewer":
        raise HTTPException(status_code=403, detail="Prohibido")
    content = await upload.read()
    try:
        extension = inspect_upload(upload.filename or "", content)
    except FileRejected as exc:
        raise HTTPException(status_code=422, detail="Datos no validos") from exc
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    digest = hashlib.sha256(content).hexdigest()
    existing = await session.scalar(
        select(Document).where(
            Document.tenant_id == tenant_id,
            Document.sha256 == digest,
            Document.project_id == project_id,
        )
    )
    revision = 1 if existing is None else existing.revision + 1
    storage_key = existing.storage_key if existing is not None else f"{tenant_id}/{uuid4().hex}.{extension}"
    if existing is None:
        await put_object(session, storage_key, content)
    document = Document(
        id=str(uuid4()),
        tenant_id=tenant_id,
        project_id=project_id,
        original_name=(upload.filename or "documento")[:255],
        storage_key=storage_key,
        sha256=digest,
        extension=extension,
        revision=revision,
        status="stored",
        access_policy="tenant",
        created_by=str(principal["sub"]),
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    session.add(document)
    await session.commit()
    await process_document(session, document.id)
    await session.refresh(document)
    return _out(document)


@router.get("/api/v1/documents/{document_id}", response_model=DocumentOut)
async def get_document(
    document_id: str, request: Request, session: AsyncSession = Depends(get_session)
) -> DocumentOut:
    principal = _principal(request)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    document = await session.scalar(select(Document).where(Document.id == document_id, Document.tenant_id == tenant_id))
    if document is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    return _out(document)


@router.get("/api/v1/documents/{document_id}/chunks", response_model=list[ChunkOut])
async def chunks(
    document_id: str,
    request: Request,
    q: str = "",
    session: AsyncSession = Depends(get_session),
) -> list[ChunkOut]:
    principal = _principal(request)
    tenant_id = str(principal["tenant_id"])
    await bind_tenant(session, tenant_id)
    document = await session.scalar(select(Document).where(Document.id == document_id, Document.tenant_id == tenant_id))
    if document is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    found = await search_chunks(session, tenant_id, q)
    return [
        ChunkOut(document_id=row.document_id, page=row.page, text=row.text)
        for row in found
        if row.document_id == document.id
    ]
