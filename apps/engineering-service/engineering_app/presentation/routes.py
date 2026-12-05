from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from engineering_app.infrastructure.store import CalculationRun, DrawingRevision, get_session

router = APIRouter()
DXF_TEMPLATE = "0\nSECTION\n2\nHEADER\n999\nMOCK ONLY\n9\n$ACADVER\n1\nAC1021\n0\nENDSEC\n0\nEOF\n"


class CalcIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: str = Field(min_length=36, max_length=36)
    power_w: int = Field(ge=0, le=10_000_000)
    length_m: int = Field(ge=0, le=100_000)
    voltage_v: int = Field(ge=0, le=100_000)


class CalcOut(BaseModel):
    id: str
    project_id: str
    provider_mode: str
    status: str
    is_engineering_validated: bool


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


@router.post("/api/v1/calculations", response_model=CalcOut, status_code=201)
async def create_calc(body: CalcIn, request: Request, session: AsyncSession = Depends(get_session)) -> CalcOut:
    principal = _principal(request)
    incomplete = body.power_w == 0 or body.length_m == 0 or body.voltage_v == 0
    row = CalculationRun(
        id=str(uuid4()),
        tenant_id=str(principal["tenant_id"]),
        project_id=body.project_id,
        provider_mode="MOCK",
        status="incomplete" if incomplete else "mock_result",
        is_engineering_validated=False,
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    session.add(row)
    await session.commit()
    return CalcOut(
        id=row.id,
        project_id=row.project_id,
        provider_mode=row.provider_mode,
        status=row.status,
        is_engineering_validated=row.is_engineering_validated,
    )


@router.get("/api/v1/calculations/{calc_id}", response_model=CalcOut)
async def get_calc(calc_id: str, request: Request, session: AsyncSession = Depends(get_session)) -> CalcOut:
    principal = _principal(request)
    row = await session.scalar(
        select(CalculationRun).where(CalculationRun.id == calc_id, CalculationRun.tenant_id == principal["tenant_id"])
    )
    if row is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    return CalcOut(
        id=row.id,
        project_id=row.project_id,
        provider_mode=row.provider_mode,
        status=row.status,
        is_engineering_validated=row.is_engineering_validated,
    )


class DrawingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: str = Field(min_length=36, max_length=36)
    drawing_number: str = Field(min_length=1, max_length=64)
    layers: list[str] = Field(min_length=1, max_length=20)


class DrawingOut(BaseModel):
    id: str
    drawing_number: str
    revision: str
    electrically_valid: bool


@router.post("/api/v1/drawings", response_model=DrawingOut, status_code=201)
async def create_drawing(
    body: DrawingIn, request: Request, session: AsyncSession = Depends(get_session)
) -> DrawingOut:
    principal = _principal(request)
    if "UNIFILAR" not in body.layers:
        raise HTTPException(status_code=422, detail="Datos no validos")
    row = DrawingRevision(
        id=str(uuid4()),
        tenant_id=str(principal["tenant_id"]),
        project_id=body.project_id,
        drawing_number=body.drawing_number,
        revision="A",
        dxf=DXF_TEMPLATE,
        electrically_valid=False,
    )
    session.add(row)
    await session.commit()
    return DrawingOut(
        id=row.id, drawing_number=row.drawing_number, revision=row.revision, electrically_valid=False
    )


@router.get("/api/v1/drawings/{drawing_id}/dxf")
async def download_dxf(drawing_id: str, request: Request, session: AsyncSession = Depends(get_session)):
    from fastapi.responses import PlainTextResponse

    principal = _principal(request)
    row = await session.scalar(
        select(DrawingRevision).where(
            DrawingRevision.id == drawing_id, DrawingRevision.tenant_id == principal["tenant_id"]
        )
    )
    if row is None or row.electrically_valid:
        raise HTTPException(status_code=404, detail="No encontrado")
    return PlainTextResponse(row.dxf, headers={"X-Electrically-Valid": "false"})
