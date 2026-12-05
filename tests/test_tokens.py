import time

import jwt
import pytest
from ixentia_auth import TokenError, decode_token, encode_token
from ixentia_auth.tokens import ISSUER


def _token(private: str, audience: str = "project-service", **overrides: object) -> str:
    ttl = int(overrides.pop("ttl_seconds", 300))
    return encode_token(
        private_key=private,
        subject="user-1",
        tenant_id="11111111-1111-1111-1111-111111111111",
        audience=audience,
        role="engineer",
        ttl_seconds=ttl,
    )


def test_roundtrip(jwt_keys: tuple[str, str]) -> None:
    private, public = jwt_keys
    payload = decode_token(_token(private), public, ["project-service", "ixentia-edge"])
    assert payload["sub"] == "user-1"
    assert payload["tenant_id"] == "11111111-1111-1111-1111-111111111111"
    assert payload["aud"] == "project-service"


def test_wrong_audience(jwt_keys: tuple[str, str]) -> None:
    private, public = jwt_keys
    with pytest.raises(TokenError):
        decode_token(_token(private, "document-service"), public, "project-service")


def test_expired_token(jwt_keys: tuple[str, str]) -> None:
    private, public = jwt_keys
    payload = {
        "iss": ISSUER,
        "sub": "user-1",
        "aud": "project-service",
        "iat": int(time.time()) - 120,
        "exp": int(time.time()) - 60,
        "tenant_id": "11111111-1111-1111-1111-111111111111",
        "role": "engineer",
        "token_use": "user",
    }
    token = jwt.encode(payload, private, algorithm="RS256")
    with pytest.raises(TokenError):
        decode_token(token, public, "project-service")


def test_rejects_none_algorithm(jwt_keys: tuple[str, str]) -> None:
    _, public = jwt_keys
    payload = {
        "iss": ISSUER,
        "sub": "user-1",
        "aud": "project-service",
        "exp": int(time.time()) + 60,
        "tenant_id": "11111111-1111-1111-1111-111111111111",
        "role": "engineer",
        "token_use": "user",
    }
    token = jwt.encode(payload, "", algorithm="none")
    with pytest.raises(TokenError):
        decode_token(token, public, "project-service")


def test_ttl_too_long(jwt_keys: tuple[str, str]) -> None:
    private, _ = jwt_keys
    with pytest.raises(TokenError):
        encode_token(
            private_key=private,
            subject="user-1",
            tenant_id="11111111-1111-1111-1111-111111111111",
            audience="project-service",
            role="engineer",
            ttl_seconds=3600,
        )
