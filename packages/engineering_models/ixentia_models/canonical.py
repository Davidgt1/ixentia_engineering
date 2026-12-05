"""Entidades de intercambio. No copian el formato de un fabricante."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

MOCK_WARNING = (
    "MOCK ONLY: este resultado no es un calculo, plano ni presupuesto real "
    "y no tiene validez tecnica."
)
ProviderMode = Literal["MOCK", "FILE_IMPORT", "FILE_EXPORT", "VENDOR_DESKTOP", "VENDOR_API"]


class Project(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    tenant_id: UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=200)
    project_type: str = Field(min_length=1, max_length=40)
    country: str = Field(min_length=2, max_length=2)
    status: str = Field(min_length=1, max_length=40)


class Circuit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    project_id: UUID
    tag: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1, max_length=300)
    voltage_v: int = Field(ge=1, le=100000)
    phases: int = Field(ge=1, le=3)
    power_w: float = Field(ge=0, le=100_000_000)
    length_m: float = Field(ge=0, le=100_000)
    design_input_status: Literal["COMPLETE", "MISSING_INPUT"]


class Equipment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    project_id: UUID
    tag: str = Field(min_length=1, max_length=64)
    asset_type: str = Field(min_length=1, max_length=80)
    manufacturer: str = Field(default="", max_length=120)
    model: str = Field(default="", max_length=120)


class CalculationRun(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    project_id: UUID
    provider_mode: ProviderMode
    engine_name: str = Field(max_length=80)
    is_engineering_validated: bool
    is_real_calculation: bool
    warning: str = Field(max_length=500)
    mock: bool


class DrawingRevision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    project_id: UUID
    drawing_number: str = Field(min_length=1, max_length=40)
    revision: str = Field(min_length=1, max_length=20)
    provider_mode: ProviderMode
    electrically_valid: bool
    mock: bool


class BudgetItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=40)
    description: str = Field(min_length=1, max_length=300)
    unit: str = Field(min_length=1, max_length=20)
    quantity: float = Field(ge=0)
    unit_price: float = Field(ge=0)
    source_system: str = Field(max_length=40)


class Requirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    project_id: UUID
    code: str = Field(min_length=1, max_length=40)
    description: str = Field(min_length=1, max_length=2000)
    source_page: int = Field(ge=1, le=10000)
    status: str = Field(max_length=40)


class Deliverable(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    project_id: UUID
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=200)
    discipline: str = Field(min_length=1, max_length=80)
    revision: str = Field(min_length=1, max_length=20)
    status: str = Field(max_length=40)
    created_at: datetime | None = None
