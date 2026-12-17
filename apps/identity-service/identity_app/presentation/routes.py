from __future__ import annotations

import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from identity_app.application.service import (
    INVALID,
    SERVICE_AUDIENCES,
    add_workspace,
    authenticate,
    confirm_password,
    create_organization_user,
    issue_access_token,
    issue_refresh,
    new_csrf,
    replace_password,
    rotate_refresh,
)
from identity_app.domain.policies import password_accepted
from identity_app.infrastructure.db import get_session
from identity_app.infrastructure.models import Membership, Organization, User

router = APIRouter()


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)


class UserIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=320)
    display_name: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=12, max_length=128)
    role: str = Field(pattern="^(admin|engineer|reviewer|viewer)$")


class ExchangeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    audience: str = Field(min_length=3, max_length=64)


class UserOut(BaseModel):
    id: str
    email: str
    display_name: str
    role: str
    tenant_id: str


class OrganizationOut(BaseModel):
    id: str
    name: str
    subscription_plan: str


class WorkspaceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=200)


class WorkspaceOut(BaseModel):
    id: str
    name: str
    role: str
    current: bool


_WORKSPACE_ID = re.compile(r"^[0-9a-fA-F-]{36}$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_WRITERS = frozenset({"admin", "engineer"})


class ProfileIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=320)
    current_password: str = Field(min_length=1, max_length=128)


class PasswordIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


def _set_session(response: Response, access: str, refresh: str, csrf: str) -> None:
    response.set_cookie("access_token", access, httponly=True, secure=True, samesite="strict", path="/", max_age=900)
    response.set_cookie(
        "refresh_token",
        refresh,
        httponly=True,
        secure=True,
        samesite="strict",
        path="/api/v1/auth",
        max_age=60 * 60 * 24 * 7,
    )
    response.set_cookie(
        "csrf_token",
        csrf,
        httponly=False,
        secure=True,
        samesite="strict",
        path="/",
        max_age=60 * 60 * 24 * 7,
    )


def _principal(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not isinstance(user, dict):
        raise HTTPException(status_code=401, detail="No autorizado")
    return user


@router.post("/api/v1/auth/login", response_model=UserOut)
async def login(body: LoginIn, response: Response, session: AsyncSession = Depends(get_session)) -> UserOut:
    result = await authenticate(session, body.email, body.password)
    if result is None:
        raise HTTPException(status_code=401, detail=INVALID)
    user, membership = result
    access = issue_access_token(user, membership, "ixentia-edge")
    refresh = await issue_refresh(session, user, membership)
    _set_session(response, access, refresh, new_csrf())
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=membership.role,
        tenant_id=membership.organization_id,
    )


@router.post("/api/v1/auth/refresh", response_model=UserOut)
async def refresh(request: Request, response: Response, session: AsyncSession = Depends(get_session)) -> UserOut:
    raw = request.cookies.get("refresh_token", "")
    csrf_cookie = request.cookies.get("csrf_token", "")
    csrf_header = request.headers.get("x-csrf-token", "")
    if not raw or not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
        raise HTTPException(status_code=401, detail="No autorizado")
    rotated = await rotate_refresh(session, raw)
    if rotated is None:
        response.delete_cookie("access_token", path="/")
        response.delete_cookie("refresh_token", path="/api/v1/auth")
        raise HTTPException(status_code=401, detail="No autorizado")
    user, membership, replacement = rotated
    access = issue_access_token(user, membership, "ixentia-edge")
    _set_session(response, access, replacement, new_csrf())
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=membership.role,
        tenant_id=membership.organization_id,
    )


@router.post("/api/v1/auth/logout")
async def logout(response: Response) -> dict[str, str]:
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/api/v1/auth")
    response.delete_cookie("csrf_token", path="/")
    return {"status": "ok"}


@router.post("/api/v1/auth/token")
async def exchange(body: ExchangeIn, request: Request, session: AsyncSession = Depends(get_session)) -> dict[str, str]:
    principal = _principal(request)
    if principal.get("token_use") != "user":
        raise HTTPException(status_code=403, detail="Prohibido")
    if body.audience not in SERVICE_AUDIENCES:
        raise HTTPException(status_code=422, detail="Datos no validos")
    user = await session.get(User, principal["sub"])
    membership = await session.scalar(
        select(Membership).where(
            Membership.user_id == principal["sub"],
            Membership.organization_id == principal["tenant_id"],
        )
    )
    if user is None or membership is None:
        raise HTTPException(status_code=401, detail="No autorizado")
    token = issue_access_token(user, membership, body.audience, ttl_seconds=120)
    return {"access_token": token, "token_type": "bearer", "expires_in": "120"}


@router.get("/api/v1/auth/me", response_model=UserOut)
async def me(request: Request, session: AsyncSession = Depends(get_session)) -> UserOut:
    principal = _principal(request)
    user = await session.get(User, principal["sub"])
    if user is None:
        raise HTTPException(status_code=401, detail="No autorizado")
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=str(principal["role"]),
        tenant_id=str(principal["tenant_id"]),
    )


@router.post("/api/v1/auth/profile", response_model=UserOut)
async def update_profile(body: ProfileIn, request: Request, session: AsyncSession = Depends(get_session)) -> UserOut:
    principal = _principal(request)
    if principal.get("token_use") != "user":
        raise HTTPException(status_code=403, detail="Prohibido")
    email = body.email.strip().lower()
    name = body.display_name.strip()
    if not name or _EMAIL.fullmatch(email) is None:
        raise HTTPException(status_code=422, detail="Datos no validos")
    user = await session.get(User, principal["sub"])
    if user is None or not await confirm_password(session, user, body.current_password):
        raise HTTPException(status_code=401, detail="No autorizado")
    if email != user.email:
        taken = await session.scalar(select(User).where(User.email == email))
        if taken is not None:
            raise HTTPException(status_code=409, detail="No se pudo actualizar el perfil")
        user.email = email
    user.display_name = name
    await session.commit()
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=str(principal["role"]),
        tenant_id=str(principal["tenant_id"]),
    )


@router.post("/api/v1/auth/password")
async def update_password(body: PasswordIn, request: Request, session: AsyncSession = Depends(get_session)) -> dict[str, str]:
    principal = _principal(request)
    if principal.get("token_use") != "user":
        raise HTTPException(status_code=403, detail="Prohibido")
    if not password_accepted(body.new_password) or body.new_password == body.current_password:
        raise HTTPException(status_code=422, detail="Datos no validos")
    user = await session.get(User, principal["sub"])
    if user is None or not await confirm_password(session, user, body.current_password):
        raise HTTPException(status_code=401, detail="No autorizado")
    await replace_password(session, user, body.new_password)
    return {"status": "ok"}


@router.get("/api/v1/auth/workspaces", response_model=list[WorkspaceOut])
async def list_workspaces(request: Request, session: AsyncSession = Depends(get_session)) -> list[WorkspaceOut]:
    principal = _principal(request)
    rows = (
        await session.execute(
            select(Organization, Membership)
            .join(Membership, Membership.organization_id == Organization.id)
            .where(Membership.user_id == principal["sub"])
            .order_by(Organization.created_at.asc())
        )
    ).all()
    current = str(principal["tenant_id"])
    return [
        WorkspaceOut(id=organization.id, name=organization.name, role=membership.role, current=organization.id == current)
        for organization, membership in rows
    ]


@router.post("/api/v1/auth/workspaces", response_model=WorkspaceOut, status_code=201)
async def create_workspace(
    body: WorkspaceIn, request: Request, session: AsyncSession = Depends(get_session)
) -> WorkspaceOut:
    principal = _principal(request)
    if principal.get("token_use") != "user" or principal.get("role") not in _WRITERS:
        raise HTTPException(status_code=403, detail="Prohibido")
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Datos no validos")
    user = await session.get(User, principal["sub"])
    if user is None:
        raise HTTPException(status_code=401, detail="No autorizado")
    organization, membership = await add_workspace(session, user_id=user.id, name=name, role=str(principal["role"]))
    return WorkspaceOut(id=organization.id, name=organization.name, role=membership.role, current=False)


@router.post("/api/v1/auth/workspaces/{organization_id}/name", response_model=WorkspaceOut)
async def rename_workspace(
    organization_id: str, body: WorkspaceIn, request: Request, session: AsyncSession = Depends(get_session)
) -> WorkspaceOut:
    principal = _principal(request)
    if principal.get("token_use") != "user" or principal.get("role") not in _WRITERS:
        raise HTTPException(status_code=403, detail="Prohibido")
    if not _WORKSPACE_ID.fullmatch(organization_id):
        raise HTTPException(status_code=404, detail="No encontrado")
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="Datos no validos")
    organization = await session.get(Organization, organization_id)
    membership = await session.scalar(
        select(Membership).where(
            Membership.user_id == principal["sub"],
            Membership.organization_id == organization_id,
        )
    )
    if organization is None or membership is None or membership.role not in _WRITERS:
        raise HTTPException(status_code=404, detail="No encontrado")
    organization.name = name
    await session.commit()
    return WorkspaceOut(
        id=organization.id,
        name=organization.name,
        role=membership.role,
        current=organization.id == str(principal["tenant_id"]),
    )


@router.post("/api/v1/auth/workspaces/{organization_id}/open", response_model=UserOut)
async def open_workspace(
    organization_id: str, request: Request, response: Response, session: AsyncSession = Depends(get_session)
) -> UserOut:
    principal = _principal(request)
    if principal.get("token_use") != "user":
        raise HTTPException(status_code=403, detail="Prohibido")
    if not _WORKSPACE_ID.fullmatch(organization_id):
        raise HTTPException(status_code=404, detail="No encontrado")
    user = await session.get(User, principal["sub"])
    membership = await session.scalar(
        select(Membership).where(
            Membership.user_id == principal["sub"],
            Membership.organization_id == organization_id,
        )
    )
    if user is None or membership is None:
        raise HTTPException(status_code=404, detail="No encontrado")
    access = issue_access_token(user, membership, "ixentia-edge")
    refresh = await issue_refresh(session, user, membership)
    _set_session(response, access, refresh, new_csrf())
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=membership.role,
        tenant_id=membership.organization_id,
    )


@router.get("/api/v1/organizations", response_model=list[OrganizationOut])
async def organizations(request: Request, session: AsyncSession = Depends(get_session)) -> list[OrganizationOut]:
    principal = _principal(request)
    organization = await session.get(Organization, principal["tenant_id"])
    if organization is None:
        return []
    return [
        OrganizationOut(id=organization.id, name=organization.name, subscription_plan=organization.subscription_plan)
    ]


@router.get("/api/v1/users", response_model=list[UserOut])
async def users(request: Request, session: AsyncSession = Depends(get_session)) -> list[UserOut]:
    principal = _principal(request)
    rows = (
        await session.execute(
            select(User, Membership)
            .join(Membership, Membership.user_id == User.id)
            .where(Membership.organization_id == principal["tenant_id"])
        )
    ).all()
    return [
        UserOut(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            role=membership.role,
            tenant_id=membership.organization_id,
        )
        for user, membership in rows
    ]


@router.post("/api/v1/users", response_model=UserOut, status_code=201)
async def create_user(body: UserIn, request: Request, session: AsyncSession = Depends(get_session)) -> UserOut:
    principal = _principal(request)
    if principal.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Prohibido")
    if not password_accepted(body.password):
        raise HTTPException(status_code=422, detail="Datos no validos")
    existing = await session.scalar(select(User).where(User.email == body.email.strip().lower()))
    if existing is not None:
        raise HTTPException(status_code=409, detail="No se pudo crear el usuario")
    user, membership = await create_organization_user(
        session,
        organization_name="",
        email=body.email,
        display_name=body.display_name,
        password=body.password,
        role=body.role,
        organization_id=str(principal["tenant_id"]),
    )
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=membership.role,
        tenant_id=membership.organization_id,
    )
