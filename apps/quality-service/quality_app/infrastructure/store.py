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


class Requirement(Base):
    __tablename__ = "requirements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)


class Issue(Base):
    __tablename__ = "issues"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)


class Change(Base):
    __tablename__ = "changes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    old_revision: Mapped[str] = mapped_column(String(20), nullable=False)
    new_revision: Mapped[str] = mapped_column(String(20), nullable=False)
    impact_level: Mapped[str] = mapped_column(String(20), nullable=False)


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    requirement_id: Mapped[str] = mapped_column(String(36), nullable=False)
    decision: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


_engine = None
_factory = None


def factory() -> async_sessionmaker[AsyncSession]:
    global _engine, _factory
    if _factory is None:
        url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./.pytest-db/quality.db")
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
