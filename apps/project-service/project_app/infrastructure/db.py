from __future__ import annotations

import os
from collections.abc import AsyncIterator

from ixentia_sdk.db import make_async_engine
from ixentia_sdk.outbox import OutboxBase
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from project_app.infrastructure.models import Base

_engine = None
_session_factory = None
_RLS = (
    "ALTER TABLE projects ENABLE ROW LEVEL SECURITY",
    "ALTER TABLE projects FORCE ROW LEVEL SECURITY",
    "DROP POLICY IF EXISTS tenant_projects ON projects",
    "CREATE POLICY tenant_projects ON projects USING (tenant_id = current_setting('app.tenant_id', true)) "
    "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))",
    "ALTER TABLE boards ENABLE ROW LEVEL SECURITY",
    "ALTER TABLE boards FORCE ROW LEVEL SECURITY",
    "DROP POLICY IF EXISTS tenant_boards ON boards",
    "CREATE POLICY tenant_boards ON boards USING (tenant_id = current_setting('app.tenant_id', true)) "
    "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))",
    "ALTER TABLE circuits ENABLE ROW LEVEL SECURITY",
    "ALTER TABLE circuits FORCE ROW LEVEL SECURITY",
    "DROP POLICY IF EXISTS tenant_circuits ON circuits",
    "CREATE POLICY tenant_circuits ON circuits USING (tenant_id = current_setting('app.tenant_id', true)) "
    "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))",
    "ALTER TABLE equipment ENABLE ROW LEVEL SECURITY",
    "ALTER TABLE equipment FORCE ROW LEVEL SECURITY",
    "DROP POLICY IF EXISTS tenant_equipment ON equipment",
    "CREATE POLICY tenant_equipment ON equipment USING (tenant_id = current_setting('app.tenant_id', true)) "
    "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))",
    "ALTER TABLE deliverables ENABLE ROW LEVEL SECURITY",
    "ALTER TABLE deliverables FORCE ROW LEVEL SECURITY",
    "DROP POLICY IF EXISTS tenant_deliverables ON deliverables",
    "CREATE POLICY tenant_deliverables ON deliverables USING (tenant_id = current_setting('app.tenant_id', true)) "
    "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))",
    "ALTER TABLE pem_changes ENABLE ROW LEVEL SECURITY",
    "ALTER TABLE pem_changes FORCE ROW LEVEL SECURITY",
    "DROP POLICY IF EXISTS tenant_pem_changes ON pem_changes",
    "CREATE POLICY tenant_pem_changes ON pem_changes USING (tenant_id = current_setting('app.tenant_id', true)) "
    "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))",
)
_COLUMNS = (
    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS building_use VARCHAR(40) NOT NULL DEFAULT ''",
    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS pem_version INTEGER NOT NULL DEFAULT 1",
    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS premises_json JSON NOT NULL DEFAULT '{}'::json",
    "ALTER TABLE circuits ADD COLUMN IF NOT EXISTS section_mm2 DOUBLE PRECISION",
    "ALTER TABLE circuits ADD COLUMN IF NOT EXISTS protection_a INTEGER",
    "ALTER TABLE circuits ADD COLUMN IF NOT EXISTS conductor VARCHAR(8) NOT NULL DEFAULT 'Cu'",
)


def database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./.pytest-db/project.db")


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
        for statement in (*_COLUMNS, *_RLS):
            await connection.execute(text(statement))


async def reset_db() -> None:
    async with _require_engine().begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(OutboxBase.metadata.drop_all)
    await init_db()


async def get_session() -> AsyncIterator[AsyncSession]:
    factory = session_factory()
    async with factory() as session:
        yield session


async def bind_tenant(session: AsyncSession, tenant_id: str) -> None:
    if session.get_bind().dialect.name == "postgresql":
        await session.execute(text("SELECT set_config('app.tenant_id', :tenant, true)"), {"tenant": tenant_id})
