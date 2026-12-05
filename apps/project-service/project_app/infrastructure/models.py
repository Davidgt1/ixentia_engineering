from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    client_id: Mapped[str] = mapped_column(String(36), nullable=False, default="")
    project_type: Mapped[str] = mapped_column(String(40), nullable=False, default="bt")
    country: Mapped[str] = mapped_column(String(80), nullable=False, default="ES")
    region: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="draft")
    revision: Mapped[str] = mapped_column(String(20), nullable=False, default="A")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class Board(Base):
    __tablename__ = "boards"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    tag: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    voltage_v: Mapped[int] = mapped_column(nullable=False)
    phases: Mapped[int] = mapped_column(nullable=False)
    earthing_system: Mapped[str] = mapped_column(String(16), nullable=False, default="TT")


class Circuit(Base):
    __tablename__ = "circuits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    board_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    tag: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    load_type: Mapped[str] = mapped_column(String(40), nullable=False, default="lighting")
    voltage_v: Mapped[int] = mapped_column(nullable=False)
    phases: Mapped[int] = mapped_column(nullable=False, default=1)
    power_w: Mapped[int] = mapped_column(nullable=False, default=0)
    length_m: Mapped[int] = mapped_column(nullable=False, default=0)


class Equipment(Base):
    __tablename__ = "equipment"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    tag: Mapped[str] = mapped_column(String(64), nullable=False)
    asset_type: Mapped[str] = mapped_column(String(40), nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    model: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    properties_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)


class Deliverable(Base):
    __tablename__ = "deliverables"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    project_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    discipline: Mapped[str] = mapped_column(String(40), nullable=False, default="electrical")
    revision: Mapped[str] = mapped_column(String(20), nullable=False, default="A")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="draft")
