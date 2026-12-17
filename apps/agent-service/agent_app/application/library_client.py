"""Acceso a la biblioteca de document-service.

Igual que con el PEM: agent-service canjea el token del usuario por uno de 120 s con audiencia
`document-service` y llama por mTLS. document-service aplica el tenant y el rol de quien actúa.
"""

from __future__ import annotations

import os
from typing import Protocol

from agent_app.application.pem_client import _client


class LibraryUnavailable(RuntimeError):
    """La biblioteca no responde o el canje falla."""


class LibrarySource(Protocol):
    async def documents(self, user_token: str) -> list[dict]: ...

    async def search(
        self, user_token: str, query: str, *, document_ids: list[str] | None, knowledge_type: str | None, limit: int
    ) -> list[dict]: ...


class HttpLibrarySource:
    def __init__(self) -> None:
        self.identity = _client(os.getenv("IDENTITY_URL", "https://identity-service:8000"), "identity-service")
        self.document = _client(os.getenv("DOCUMENT_URL", "https://document-service:8000"), "document-service")

    async def _token(self, user_token: str) -> str:
        try:
            response = await self.identity.request(
                "POST",
                "/api/v1/auth/token",
                json={"audience": "document-service"},
                headers={"Authorization": f"Bearer {user_token}"},
            )
        except Exception as exc:
            raise LibraryUnavailable("identidad") from exc
        token = response.json().get("access_token") if response.status_code == 200 else None
        if not isinstance(token, str) or not token:
            raise LibraryUnavailable("canje")
        return token

    async def _get(self, path: str, user_token: str, params: list[tuple[str, str]] | None = None):
        token = await self._token(user_token)
        try:
            response = await self.document.request(
                "GET", path, params=params or [], headers={"Authorization": f"Bearer {token}"}
            )
        except Exception as exc:
            raise LibraryUnavailable("documentos") from exc
        if response.status_code != 200:
            raise LibraryUnavailable(f"respuesta {response.status_code}")
        data = response.json()
        if not isinstance(data, list):
            raise LibraryUnavailable("formato")
        return data

    async def documents(self, user_token: str) -> list[dict]:
        return await self._get("/api/v1/documents/library", user_token)

    async def search(
        self, user_token: str, query: str, *, document_ids: list[str] | None, knowledge_type: str | None, limit: int
    ) -> list[dict]:
        params = [("q", query[:300]), ("limit", str(limit))]
        params += [("document_id", item) for item in (document_ids or [])[:20]]
        if knowledge_type:
            params.append(("knowledge_type", knowledge_type))
        return await self._get("/api/v1/documents/library/search", user_token, params)


_source: LibrarySource | None = None


def library_source() -> LibrarySource:
    global _source
    if _source is None:
        _source = HttpLibrarySource()
    return _source


def set_library_source(source: LibrarySource | None) -> None:
    global _source
    _source = source
