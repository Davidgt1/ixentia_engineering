from __future__ import annotations

import os
from collections.abc import AsyncIterator

from ixentia_sdk.db import make_async_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from identity_app.infrastructure.models import Base

_engine = None
_session_factory = None


def database_url() -> str:
    return os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./.pytest-db/identity.db")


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


async def reset_db() -> None:
    async with _require_engine().begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await init_db()


async def get_session() -> AsyncIterator[AsyncSession]:
    factory = session_factory()
    async with factory() as session:
        yield session
