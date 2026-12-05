from __future__ import annotations

import os
from collections.abc import AsyncIterator
from datetime import datetime

from ixentia_sdk.db import make_async_engine
from sqlalchemy import DateTime, String
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class DrawingRevision(Base):
    __tablename__ = "drawing_revisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), nullable=False)
    drawing_number: Mapped[str] = mapped_column(String(64), nullable=False)
    revision: Mapped[str] = mapped_column(String(20), nullable=False)
    dxf: Mapped[str] = mapped_column(String, nullable=False)
    electrically_valid: Mapped[bool] = mapped_column(nullable=False, default=False)


class CalculationRun(Base):
    __tablename__ = "calculation_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), nullable=False)
    provider_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    is_engineering_validated: Mapped[bool] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


_engine = None
_factory = None


def factory() -> async_sessionmaker[AsyncSession]:
    global _engine, _factory
    if _factory is None:
        url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./.pytest-db/engineering.db")
        if url.startswith("sqlite"):
            os.makedirs(".pytest-db", exist_ok=True)
        _engine = make_async_engine(url)
        _factory = async_sessionmaker(_engine, expire_on_commit=False)
    return _factory


async def init_db() -> None:
    factory()
    if _engine is None:
        raise RuntimeError("motor no inicializado")
    async with _engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)


async def reset_db() -> None:
    factory()
    if _engine is None:
        raise RuntimeError("motor no inicializado")
    async with _engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await init_db()


async def get_session() -> AsyncIterator[AsyncSession]:
    async with factory()() as session:
        yield session
