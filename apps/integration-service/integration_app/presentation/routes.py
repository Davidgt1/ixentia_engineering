from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from ixentia_sdk.http import SsrfError
from pydantic import BaseModel, ConfigDict, Field

from integration_app.application.caneco import CanecoBTAdapter
from integration_app.application.menfis import MenfisGOAdapter
from integration_app.application.zwcad import ZWCADAdapter

router = APIRouter()
ADAPTER = CanecoBTAdapter()
ZWCAD = ZWCADAdapter()
MENFIS = MenfisGOAdapter()


CONNECTORS = (
    {
        "id": "caneco-bt",
        "name": "Caneco BT",
        "agent_id": "electrical-calculation",
        "mode": "mock",
        "exchange": "XML ixentia-caneco-mock/1",
        "detail": 'Sin Local Bridge: la entrada y el resultado son XML de prueba con mock="true".',
    },
    {
        "id": "zwcad",
        "name": "ZWCAD / AutoCAD",
        "agent_id": "cad-unifilar",
        "mode": "mock",
        "exchange": "DXF ASCII real + DWG mock",
        "detail": "El DXF se genera desde el PEM; el DWG es un marcador IXENTIA-MOCK-DWG, no un DWG de Autodesk.",
    },
    {
        "id": "menfis-go",
        "name": "Menfis",
        "agent_id": "budget-engineer",
        "mode": "mock",
        "exchange": "BC3 FIEBDC-3 + XML ixentia-menfis-mock/1",
        "detail": "Precios de prueba. La importación real requiere Local Bridge y licencia de Menfis.",
    },
    {
        "id": "local-bridge",
        "name": "Ixentia Local Bridge",
        "agent_id": None,
        "mode": "needs_configuration",
        "exchange": "Diseño en docs/local-bridge.md",
        "detail": "No implementado. Ningún resultado se marca como real mientras no haya un bridge emparejado.",
    },
)


class ConnectorOut(BaseModel):
    id: str
    name: str
    agent_id: str | None
    mode: str
    exchange: str
    detail: str


class JobIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_code: str = Field(min_length=1, max_length=64)
    callback_url: str | None = Field(default=None, max_length=300)


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


@router.get("/api/v1/integrations/connectors", response_model=list[ConnectorOut])
async def connectors(request: Request) -> list[ConnectorOut]:
    _principal(request)
    return [ConnectorOut(**item) for item in CONNECTORS]


@router.post("/api/v1/integrations/caneco/jobs", status_code=201)
async def caneco_job(body: JobIn, request: Request) -> dict:
    _principal(request)
    try:
        return ADAPTER.submit(body.project_code, body.callback_url)
    except SsrfError as exc:
        raise HTTPException(status_code=422, detail="Datos no validos") from exc


@router.post("/api/v1/integrations/zwcad/drawings", status_code=201)
async def zwcad_drawing(body: JobIn, request: Request) -> dict:
    _principal(request)
    dxf, valid = ZWCAD.export_unifilar(body.project_code)
    return {"drawing_number": body.project_code, "dxf": dxf, "electrically_valid": valid, "mock": True}


class Bc3Body(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content: str = Field(min_length=4, max_length=200_000)


@router.post("/api/v1/integrations/menfis/budgets", status_code=201)
async def menfis_budget(body: Bc3Body, request: Request) -> dict:
    _principal(request)
    try:
        return MENFIS.import_bc3(body.content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Datos no validos") from exc
