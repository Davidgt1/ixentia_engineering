"""Casos de uso de identidad. La clave privada solo se usa aqui."""

from __future__ import annotations

import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from ixentia_auth import encode_token, load_private_key
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from identity_app.domain.policies import locked_until, password_accepted
from identity_app.infrastructure.models import Membership, Organization, RefreshToken, User

INVALID = "Credenciales no validas"
HASHER = PasswordHasher()
DUMMY_HASH = HASHER.hash("dummy-password-not-used")
SERVICE_AUDIENCES = {
    "identity-service",
    "project-service",
    "document-service",
    "engineering-service",
    "budget-service",
    "quality-service",
    "agent-service",
    "integration-service",
    "audit-service",
    "notification-service",
}
REFRESH_DAYS = 7


def _now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _hash_refresh(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def bootstrap_admin(session: AsyncSession) -> None:
    email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
    org_name = os.getenv("BOOTSTRAP_ORG_NAME", "Ixentia Demo").strip() or "Ixentia Demo"
    if not email or not password_accepted(password):
        return
    existing = await session.scalar(select(User).where(User.email == email))
    if existing is not None:
        return
    await create_organization_user(
        session,
        organization_name=org_name,
        email=email,
        display_name="Administrador",
        password=password,
        role="admin",
    )


async def create_organization_user(
    session: AsyncSession,
    *,
    organization_name: str,
    email: str,
    display_name: str,
    password: str,
    role: str,
    organization_id: str | None = None,
) -> tuple[User, Membership]:
    if not password_accepted(password):
        raise ValueError("password")
    now = _now()
    if organization_id is None:
        organization = Organization(
            id=str(uuid4()),
            name=organization_name,
            tenant_key=str(uuid4()),
            subscription_plan="demo",
            settings={},
            created_at=now,
        )
        session.add(organization)
        await session.flush()
        organization_id = organization.id
    user = User(
        id=str(uuid4()),
        email=email.strip().lower(),
        display_name=display_name,
        password_hash=HASHER.hash(password),
        failed_attempts=0,
        locked_until=None,
        created_at=now,
    )
    membership = Membership(
        id=str(uuid4()),
        user_id=user.id,
        organization_id=organization_id,
        role=role,
        project_permissions={},
    )
    session.add(user)
    await session.flush()
    session.add(membership)
    await session.commit()
    return user, membership


async def authenticate(session: AsyncSession, email: str, password: str) -> tuple[User, Membership] | None:
    now = _now()
    user = await session.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        try:
            HASHER.verify(DUMMY_HASH, password)
        except VerifyMismatchError:
            pass
        return None
    if user.locked_until is not None and user.locked_until > now:
        try:
            HASHER.verify(DUMMY_HASH, password)
        except VerifyMismatchError:
            pass
        return None
    try:
        HASHER.verify(user.password_hash, password)
    except VerifyMismatchError:
        user.failed_attempts += 1
        user.locked_until = locked_until(user.failed_attempts, now)
        await session.commit()
        return None
    user.failed_attempts = 0
    user.locked_until = None
    await session.commit()
    membership = await session.scalar(
        select(Membership)
        .join(Organization, Organization.id == Membership.organization_id)
        .where(Membership.user_id == user.id)
        .order_by(Organization.created_at.asc())
    )
    if membership is None:
        return None
    return user, membership


async def add_workspace(session: AsyncSession, *, user_id: str, name: str, role: str) -> tuple[Organization, Membership]:
    """Un workspace nuevo es una organización. El tenant sale de aquí, nunca del cuerpo de la petición."""
    now = _now()
    organization = Organization(
        id=str(uuid4()),
        name=name,
        tenant_key=str(uuid4()),
        subscription_plan="demo",
        settings={},
        created_at=now,
    )
    membership = Membership(
        id=str(uuid4()),
        user_id=user_id,
        organization_id=organization.id,
        role=role,
        project_permissions={},
    )
    session.add(organization)
    await session.flush()
    session.add(membership)
    await session.commit()
    return organization, membership


async def confirm_password(session: AsyncSession, user: User, password: str) -> bool:
    now = _now()
    if user.locked_until is not None and user.locked_until > now:
        return False
    try:
        HASHER.verify(user.password_hash, password)
    except VerifyMismatchError:
        user.failed_attempts += 1
        user.locked_until = locked_until(user.failed_attempts, now)
        await session.commit()
        return False
    user.failed_attempts = 0
    user.locked_until = None
    return True


async def replace_password(session: AsyncSession, user: User, password: str) -> None:
    user.password_hash = HASHER.hash(password)
    user.failed_attempts = 0
    user.locked_until = None
    await session.commit()


def issue_access_token(user: User, membership: Membership, audience: str, ttl_seconds: int = 900) -> str:
    return encode_token(
        private_key=load_private_key(),
        subject=user.id,
        tenant_id=membership.organization_id,
        audience=audience,
        role=membership.role,
        ttl_seconds=ttl_seconds,
        token_use="user",  # nosec B106
    )


async def issue_refresh(session: AsyncSession, user: User, membership: Membership, family_id: str | None = None) -> str:
    raw = secrets.token_urlsafe(32)
    session.add(
        RefreshToken(
            id=str(uuid4()),
            user_id=user.id,
            organization_id=membership.organization_id,
            token_hash=_hash_refresh(raw),
            family_id=family_id or str(uuid4()),
            expires_at=_now() + timedelta(days=REFRESH_DAYS),
            revoked=False,
        )
    )
    await session.commit()
    return raw


async def rotate_refresh(session: AsyncSession, raw_token: str) -> tuple[User, Membership, str] | None:
    token_hash = _hash_refresh(raw_token)
    stored = await session.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    if stored is None:
        return None
    if stored.revoked or stored.expires_at <= _now():
        if stored.revoked:
            family = (
                await session.scalars(select(RefreshToken).where(RefreshToken.family_id == stored.family_id))
            ).all()
            for item in family:
                item.revoked = True
            await session.commit()
        return None
    stored.revoked = True
    user = await session.get(User, stored.user_id)
    membership = await session.scalar(
        select(Membership).where(
            Membership.user_id == stored.user_id,
            Membership.organization_id == stored.organization_id,
        )
    )
    if user is None or membership is None:
        await session.commit()
        return None
    replacement = await issue_refresh(session, user, membership, stored.family_id)
    return user, membership, replacement


def new_csrf() -> str:
    return secrets.token_urlsafe(32)
