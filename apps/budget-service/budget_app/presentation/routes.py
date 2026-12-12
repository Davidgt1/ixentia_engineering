from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from ixentia_parsers import parse_bc3
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from budget_app.infrastructure.store import BudgetItem, get_session

router = APIRouter()


class ItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: str = Field(min_length=36, max_length=36)
    chapter: str = Field(min_length=1, max_length=64)
    code: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1, max_length=300)
    unit: str = Field(min_length=1, max_length=16)
    quantity: float = Field(ge=0, le=1_000_000)
    unit_price: float = Field(ge=0, le=1_000_000)
    amount: float = Field(ge=0, le=1_000_000_000)


class ItemOut(ItemIn):
    id: str


class Bc3In(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: str = Field(min_length=36, max_length=36)
    content: str = Field(min_length=4, max_length=200_000)


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


def _check_amount(quantity: float, price: float, amount: float) -> None:
    expected = round(quantity * price, 2)
    if round(amount, 2) != expected:
        raise HTTPException(status_code=422, detail="Datos no validos")


@router.post("/api/v1/budgets/items", status_code=201)
async def create_item(body: ItemIn, request: Request, session: AsyncSession = Depends(get_session)) -> dict:
    principal = _principal(request)
    if principal.get("role") == "viewer":
        raise HTTPException(status_code=403, detail="Prohibido")
    _check_amount(body.quantity, body.unit_price, body.amount)
    row = BudgetItem(id=str(uuid4()), tenant_id=str(principal["tenant_id"]), **body.model_dump())
    session.add(row)
    await session.commit()
    return {"id": row.id, "amount": row.amount}


@router.get("/api/v1/budgets/items", response_model=list[ItemOut])
async def list_items(
    request: Request,
    project_id: str = Query(min_length=36, max_length=36),
    session: AsyncSession = Depends(get_session),
) -> list[ItemOut]:
    principal = _principal(request)
    rows = (
        await session.scalars(
            select(BudgetItem).where(
                BudgetItem.tenant_id == principal["tenant_id"], BudgetItem.project_id == project_id
            )
        )
    ).all()
    return [
        ItemOut(
            id=row.id,
            project_id=row.project_id,
            chapter=row.chapter,
            code=row.code,
            description=row.description,
            unit=row.unit,
            quantity=row.quantity,
            unit_price=row.unit_price,
            amount=row.amount,
        )
        for row in rows
    ]


@router.post("/api/v1/budgets/import/bc3", status_code=201)
async def import_bc3(body: Bc3In, request: Request, session: AsyncSession = Depends(get_session)) -> dict:
    principal = _principal(request)
    try:
        document = parse_bc3(body.content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Datos no validos") from exc
    for item in document.items:
        session.add(
            BudgetItem(
                id=str(uuid4()),
                tenant_id=str(principal["tenant_id"]),
                project_id=body.project_id,
                chapter="BC3",
                code=item.code,
                description=item.description,
                unit=item.unit,
                quantity=item.quantity,
                unit_price=item.price,
                amount=item.amount,
            )
        )
    await session.commit()
    return {"total": document.total, "full_validation": False, "mock": True}


@router.get("/api/v1/budgets/export/csv")
async def export_csv(request: Request, project_id: str, session: AsyncSession = Depends(get_session)):
    principal = _principal(request)
    rows = (
        await session.scalars(
            select(BudgetItem).where(
                BudgetItem.tenant_id == principal["tenant_id"], BudgetItem.project_id == project_id
            )
        )
    ).all()
    lines = ["chapter,code,quantity,unit_price,amount"]
    for row in rows:
        lines.append(f"{row.chapter},{row.code},{row.quantity},{row.unit_price},{row.amount}")
    return PlainTextResponse("\n".join(lines) + "\n", media_type="text/csv")
