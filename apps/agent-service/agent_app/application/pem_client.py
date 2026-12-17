"""Acceso al PEM de project-service.

agent-service no tiene permisos propios sobre el PEM: canjea el token del usuario en identity por uno
de 120 s con audiencia `project-service` y llama por mTLS. Así project-service aplica el rol y el tenant
del usuario que actúa.
"""

from __future__ import annotations

import os
from typing import Protocol

from ixentia_sdk.http import ServiceClient


class PemUnavailable(RuntimeError):
    """El PEM no se puede leer o escribir ahora."""


class PemConflict(RuntimeError):
    """La versión base no coincide con la actual."""


class PemForbidden(RuntimeError):
    """El usuario no tiene permiso para esta operación."""


class PemSource(Protocol):
    async def snapshot(self, project_id: str, user_token: str) -> dict: ...

    async def changes(self, project_id: str, user_token: str) -> list[dict]: ...

    async def apply(self, project_id: str, user_token: str, operation: dict) -> dict: ...

    async def record_premises(self, project_id: str, user_token: str, body: dict) -> dict: ...


def _client(base_url: str, host: str) -> ServiceClient:
    ca = os.getenv("SSL_CA_CERTS", "").strip()
    cert = os.getenv("SSL_CERTFILE", "").strip()
    key = os.getenv("SSL_KEYFILE", "").strip()
    return ServiceClient(
        base_url,
        allowed_hosts={host},
        timeout=8.0,
        verify=ca or True,
        cert=(cert, key) if cert and key else None,
        max_retries=1,
    )


class HttpPemSource:
    def __init__(self) -> None:
        self.identity = _client(os.getenv("IDENTITY_URL", "https://identity-service:8000"), "identity-service")
        self.project = _client(os.getenv("PROJECT_URL", "https://project-service:8000"), "project-service")

    async def _token(self, user_token: str) -> str:
        try:
            response = await self.identity.request(
                "POST",
                "/api/v1/auth/token",
                json={"audience": "project-service"},
                headers={"Authorization": f"Bearer {user_token}"},
            )
        except Exception as exc:
            raise PemUnavailable("identidad no disponible") from exc
        if response.status_code in {401, 403}:
            raise PemForbidden("canje denegado")
        if response.status_code != 200:
            raise PemUnavailable("canje fallido")
        token = response.json().get("access_token")
        if not isinstance(token, str) or not token:
            raise PemUnavailable("canje fallido")
        return token

    async def _call(self, method: str, path: str, user_token: str, **kwargs: object):
        token = await self._token(user_token)
        try:
            response = await self.project.request(method, path, headers={"Authorization": f"Bearer {token}"}, **kwargs)
        except Exception as exc:
            raise PemUnavailable("proyecto no disponible") from exc
        if response.status_code == 409:
            raise PemConflict("version")
        if response.status_code in {401, 403}:
            raise PemForbidden("prohibido")
        if response.status_code >= 300:
            raise PemUnavailable(f"respuesta {response.status_code}")
        return response.json()

    async def snapshot(self, project_id: str, user_token: str) -> dict:
        return await self._call("GET", f"/api/v1/projects/{project_id}/pem", user_token)

    async def changes(self, project_id: str, user_token: str) -> list[dict]:
        return await self._call("GET", f"/api/v1/projects/{project_id}/pem/changes", user_token)

    async def apply(self, project_id: str, user_token: str, operation: dict) -> dict:
        return await self._call("POST", f"/api/v1/projects/{project_id}/pem/operations", user_token, json=operation)

    async def record_premises(self, project_id: str, user_token: str, body: dict) -> dict:
        return await self._call("POST", f"/api/v1/projects/{project_id}/premises", user_token, json=body)


_source: PemSource | None = None


def pem_source() -> PemSource:
    global _source
    if _source is None:
        _source = HttpPemSource()
    return _source


def set_pem_source(source: PemSource | None) -> None:
    global _source
    _source = source
