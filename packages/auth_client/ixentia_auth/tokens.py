"""JWT RS256 con audiencia, emisor y tenant obligatorios."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import jwt

ISSUER = "https://auth.ixentia.local"
ALGORITHM = "RS256"
EDGE_AUDIENCE = "ixentia-edge"


class TokenError(Exception):
    """El token no es aceptable. El mensaje no sale al cliente."""


def encode_token(
    *,
    private_key: str,
    subject: str,
    tenant_id: str,
    audience: str,
    role: str,
    ttl_seconds: int = 900,
    token_use: str = "user",
    extra: dict[str, Any] | None = None,
) -> str:
    if ttl_seconds < 60 or ttl_seconds > 900:
        raise TokenError("ttl fuera de rango")
    if token_use not in {"user", "service"}:
        raise TokenError("uso de token no permitido")
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "iss": ISSUER,
        "sub": subject,
        "aud": audience,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl_seconds)).timestamp()),
        "jti": str(uuid4()),
        "tenant_id": tenant_id,
        "role": role,
        "token_use": token_use,
    }
    if extra:
        forbidden = {"iss", "sub", "aud", "exp", "iat", "tenant_id", "role", "token_use"}
        overlap = forbidden.intersection(extra)
        if overlap:
            raise TokenError("claims reservadas")
        payload.update(extra)
    return jwt.encode(payload, private_key, algorithm=ALGORITHM)


def decode_token(token: str, public_key: str, audience: str | list[str]) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            public_key,
            algorithms=[ALGORITHM],
            audience=audience,
            issuer=ISSUER,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError("token rechazado") from exc
    tenant_id = payload.get("tenant_id")
    role = payload.get("role")
    if not isinstance(tenant_id, str) or not tenant_id.strip():
        raise TokenError("tenant ausente")
    if not isinstance(role, str) or not role.strip():
        raise TokenError("rol ausente")
    if payload.get("token_use") not in {"user", "service"}:
        raise TokenError("uso de token ausente")
    return payload
