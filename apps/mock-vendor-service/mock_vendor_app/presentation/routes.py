"""Rutas mock. Los numeros salen de fixtures, nunca de un calculo."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from ixentia_models import MOCK_WARNING
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter()
FIXTURES = Path(__file__).resolve().parents[2] / "fixtures"


class CalculationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    circuit_ids: list[str] = Field(min_length=1, max_length=50)
    note: str | None = Field(default=None, max_length=500)


class Bc3In(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=200_000)


def _load(relative: str) -> dict:
    return json.loads((FIXTURES / relative).read_text(encoding="utf-8"))


def _mock(body: dict) -> dict:
    body["mock"] = True
    body["provider_mode"] = "MOCK"
    body["warning"] = MOCK_WARNING
    return body


@router.get("/mock/caneco/v1/projects")
def caneco_projects() -> dict:
    project = _load("caneco_bt/projects/CBT-DEMO-001.json")
    return _mock({"projects": [{"id": project["id"], "name": project["name"]}]})


@router.get("/mock/caneco/v1/projects/{project_id}")
def caneco_project(project_id: str) -> dict:
    project = _load("caneco_bt/projects/CBT-DEMO-001.json")
    if project_id != project["id"]:
        raise HTTPException(status_code=404, detail="No encontrado")
    return _mock(project)


@router.get("/mock/caneco/v1/projects/{project_id}/circuits")
def caneco_circuits(project_id: str) -> dict:
    project = _load("caneco_bt/projects/CBT-DEMO-001.json")
    if project_id != project["id"]:
        raise HTTPException(status_code=404, detail="No encontrado")
    return _mock({"project_id": project_id, "circuits": project["circuits"]})


@router.post("/mock/caneco/v1/projects/{project_id}/calculation-runs")
def caneco_calculation(project_id: str, body: CalculationIn) -> dict:
    project = _load("caneco_bt/projects/CBT-DEMO-001.json")
    if project_id != project["id"]:
        raise HTTPException(status_code=404, detail="No encontrado")
    known = {item["tag"] for item in project["circuits"]}
    if any(tag not in known for tag in body.circuit_ids):
        raise HTTPException(status_code=404, detail="No encontrado")
    return _mock(
        {
            "project_id": project_id,
            "circuit_ids": body.circuit_ids,
            "is_real_calculation": False,
            "engine": "IXENTIA_MOCK_ONLY",
            "results": project["fixture_results"],
        }
    )


@router.get("/mock/zwcad/v1/drawings")
def zwcad_drawings() -> dict:
    drawing = _load("zwcad/drawings/ZWCAD-DEMO-001.json")
    return _mock({"drawings": [{"id": drawing["id"], "title": drawing["title"]}]})


@router.get("/mock/zwcad/v1/drawings/{drawing_id}")
def zwcad_drawing(drawing_id: str) -> dict:
    drawing = _load("zwcad/drawings/ZWCAD-DEMO-001.json")
    if drawing_id != drawing["id"]:
        raise HTTPException(status_code=404, detail="No encontrado")
    return _mock(drawing)


@router.post("/mock/zwcad/v1/drawings/{drawing_id}/generate-unifilar")
def zwcad_generate(drawing_id: str) -> dict:
    drawing = _load("zwcad/drawings/ZWCAD-DEMO-001.json")
    if drawing_id != drawing["id"]:
        raise HTTPException(status_code=404, detail="No encontrado")
    return _mock(
        {
            "drawing_id": drawing_id,
            "electrically_valid": False,
            "entities": drawing["entities"],
        }
    )


@router.get("/mock/zwcad/v1/drawings/{drawing_id}/exports/dxf")
def zwcad_dxf(drawing_id: str) -> Response:
    drawing = _load("zwcad/drawings/ZWCAD-DEMO-001.json")
    if drawing_id != drawing["id"]:
        raise HTTPException(status_code=404, detail="No encontrado")
    payload = (FIXTURES / "zwcad/drawings/EL-001_unifilar_demo.dxf").read_bytes()
    return Response(
        content=payload,
        media_type="application/dxf",
        headers={"X-Provider-Mode": "MOCK", "X-Electrically-Valid": "false"},
    )


@router.get("/mock/menfis-go/v1/budgets")
def menfis_budgets() -> dict:
    budget = _load("menfis_go/budgets/MGO-DEMO-001.json")
    return _mock({"budgets": [{"id": budget["id"], "name": budget["name"]}]})


@router.get("/mock/menfis-go/v1/budgets/{budget_id}")
def menfis_budget(budget_id: str) -> dict:
    budget = _load("menfis_go/budgets/MGO-DEMO-001.json")
    if budget_id != budget["id"]:
        raise HTTPException(status_code=404, detail="No encontrado")
    return _mock(budget)


@router.get("/mock/menfis-go/v1/budgets/{budget_id}/exports/csv")
def menfis_csv(budget_id: str) -> Response:
    budget = _load("menfis_go/budgets/MGO-DEMO-001.json")
    if budget_id != budget["id"]:
        raise HTTPException(status_code=404, detail="No encontrado")
    payload = (FIXTURES / "menfis_go/exports/presupuesto_demo.csv").read_bytes()
    return Response(content=payload, media_type="text/csv", headers={"X-Provider-Mode": "MOCK"})


@router.get("/mock/menfis-go/v1/budgets/{budget_id}/exports/bc3")
def menfis_bc3(budget_id: str) -> Response:
    budget = _load("menfis_go/budgets/MGO-DEMO-001.json")
    if budget_id != budget["id"]:
        raise HTTPException(status_code=404, detail="No encontrado")
    payload = (FIXTURES / "menfis_go/exports/presupuesto_demo.bc3").read_bytes()
    return Response(
        content=payload,
        media_type="text/plain",
        headers={"X-Provider-Mode": "MOCK", "X-Fiebdc-Certified": "false"},
    )


@router.post("/mock/menfis-go/v1/imports/bc3/validate")
def menfis_validate(body: Bc3In) -> dict:
    from ixentia_parsers import parse_bc3

    try:
        parsed = parse_bc3(body.content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="contenido no aceptado") from exc
    return _mock(
        {
            "full_validation": False,
            "item_count": len(parsed.items),
            "total": parsed.total,
            "note": "Inspeccion estructural minima. No valida la especificacion FIEBDC completa.",
        }
    )
