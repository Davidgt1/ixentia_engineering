from __future__ import annotations

import os
from collections.abc import AsyncIterator

from ixentia_sdk.db import make_async_engine
from ixentia_sdk.outbox import OutboxBase
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from document_app.infrastructure.models import Base

_engine = None
_session_factory = None


def database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./.pytest-db/document.db")


def session_factory() -> async_sessionmaker[AsyncSession]:
    global _engine, _session_factory
    if _session_factory is None:
        url = database_url()
        if url.startswith("sqlite"):
            os.makedirs(".pytest-db", exist_ok=True)
        _engine = make_async_engine(url)
        _session_factory = async_sessionmaker(_engine, expire_on_commit=False)
    return _session_factory


def _require_engine():
    session_factory()
    if _engine is None:
        raise RuntimeError("motor no inicializado")
    return _engine


async def init_db() -> None:
    async with _require_engine().begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
        await connection.run_sync(OutboxBase.metadata.create_all)
        if connection.dialect.name != "postgresql":
            return
        await _ensure_vector(connection)
        await connection.execute(text("ALTER TABLE document_chunks ADD COLUMN IF NOT EXISTS embedding_vec vector(32)"))
        await connection.execute(
            text(
                "ALTER TABLE library_chunks ADD COLUMN IF NOT EXISTS tsv tsvector GENERATED ALWAYS AS "
                "(to_tsvector('spanish', coalesce(section, '') || ' ' || text)) STORED"
            )
        )
        await connection.execute(
            text("CREATE INDEX IF NOT EXISTS ix_library_chunks_tsv ON library_chunks USING GIN (tsv)")
        )
        for table in ("documents", "library_documents", "library_chunks"):
            await connection.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
            await connection.execute(text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
            await connection.execute(text(f"DROP POLICY IF EXISTS tenant_{table} ON {table}"))
            await connection.execute(
                text(
                    f"CREATE POLICY tenant_{table} ON {table} "
                    "USING (tenant_id = current_setting('app.tenant_id', true)) "
                    "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
                )
            )


async def _ensure_vector(connection) -> None:  # type: ignore[no-untyped-def]
    try:
        async with connection.begin_nested():
            await connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    except ProgrammingError as exc:
        exists = await connection.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'"))
        if exists.first() is None:
            raise RuntimeError("pgvector no esta instalado") from exc


async def reset_db() -> None:
    async with _require_engine().begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(OutboxBase.metadata.drop_all)
    await init_db()


async def get_session() -> AsyncIterator[AsyncSession]:
    async with session_factory()() as session:
        yield session


async def bind_tenant(session: AsyncSession, tenant_id: str) -> None:
    if session.get_bind().dialect.name == "postgresql":
        await session.execute(text("SELECT set_config('app.tenant_id', :tenant, true)"), {"tenant": tenant_id})
