"""Cliente del proveedor de modelos. Solo Anthropic, con lista blanca de host y sin redirecciones.

La clave sale de `ANTHROPIC_API_KEY` y nunca se registra ni se devuelve.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Protocol

import httpx

HOST = "api.anthropic.com"
ALLOWED_HOSTS = {HOST}
API_VERSION = "2023-06-01"


class LLMError(RuntimeError):
    """El proveedor no está configurado o ha fallado. El código es genérico."""


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    input_tokens: int
    output_tokens: int


class LLMClient(Protocol):
    async def complete(
        self, *, system: str, prompt: str, model: str, max_tokens: int, timeout_s: float
    ) -> Completion: ...


def configured() -> bool:
    return os.getenv("LLM_PROVIDER", "mock") == "claude" and bool(os.getenv("ANTHROPIC_API_KEY", "").strip())


def default_model() -> str:
    return os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5").strip()[:60]


class AnthropicClient:
    async def complete(self, *, system: str, prompt: str, model: str, max_tokens: int, timeout_s: float) -> Completion:
        key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        if not configured() or not key:
            raise LLMError("no_configurado")
        if HOST not in ALLOWED_HOSTS:
            raise LLMError("host")
        try:
            async with httpx.AsyncClient(timeout=timeout_s, follow_redirects=False) as client:
                response = await client.post(
                    f"https://{HOST}/v1/messages",
                    headers={"x-api-key": key, "anthropic-version": API_VERSION, "content-type": "application/json"},
                    json={
                        "model": model,
                        "max_tokens": max_tokens,
                        "temperature": 0,
                        "system": system,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
        except httpx.TimeoutException as exc:
            raise LLMError("tiempo") from exc
        except httpx.HTTPError as exc:
            raise LLMError("red") from exc
        if response.status_code in {401, 403}:
            raise LLMError("credenciales")
        if response.status_code == 429:
            raise LLMError("limite")
        if response.status_code != 200:
            raise LLMError("proveedor")
        data = response.json()
        text = "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text")
        usage = data.get("usage", {})
        return Completion(
            text=text,
            model=str(data.get("model", model))[:60],
            input_tokens=int(usage.get("input_tokens", 0)),
            output_tokens=int(usage.get("output_tokens", 0)),
        )


_client: LLMClient | None = None


def llm_client() -> LLMClient:
    global _client
    if _client is None:
        _client = AnthropicClient()
    return _client


def set_llm_client(client: LLMClient | None) -> None:
    """Solo para pruebas."""
    global _client
    _client = client
