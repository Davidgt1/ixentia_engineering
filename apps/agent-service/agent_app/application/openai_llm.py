"""Cliente de OpenAI para el chat del Workspace. La clave no se registra ni se devuelve.

El catálogo parte de los modelos que Codex ofrece en la aplicación y en la CLI.
Si la cuenta devuelve otros de la misma familia, se añaden. No se inventan identificadores.
"""

from __future__ import annotations

import os
import time
from typing import Protocol

import httpx

from agent_app.application.llm import Completion, LLMError

HOST = "api.openai.com"
CODEX_MODELS: tuple[tuple[str, str], ...] = (
    ("gpt-6.3-astra", "GPT-6.3 Astra"),
    ("gpt-6.2-sol", "GPT-6.2 Sol"),
    ("gpt-6.2-astra", "GPT-6.2 Astra"),
    ("gpt-6-astra", "GPT-6 Astra"),
    ("gpt-6.1-sol", "GPT-6.1 Sol"),
    ("gpt-6.1-terra", "GPT-6.1 Terra"),
    ("gpt-6-luna", "GPT-6 Luna"),
    ("gpt-5.3-codex", "GPT-5.3 Codex"),
)
_BLOCKED = ("embed", "whisper", "tts", "audio", "image", "realtime", "moderation", "transcribe", "dall-e")
_CACHE: tuple[float, set[str] | None] = (0.0, None)
_CACHE_S = 60.0


def openai_configured() -> bool:
    return bool(os.getenv("OPENAI_API_KEY", "").strip())


def default_model() -> str:
    chosen = os.getenv("OPENAI_MODEL", "gpt-6.2-sol").strip()[:64]
    known = {item[0] for item in CODEX_MODELS}
    return chosen if chosen in known else "gpt-6.2-sol"


def _codex_like(model_id: str) -> bool:
    name = model_id.lower()
    if any(part in name for part in _BLOCKED):
        return False
    return "codex" in name or name.startswith("gpt-6") or name.startswith("gpt-5.")


class OpenAIClient(Protocol):
    async def complete(
        self, *, system: str, prompt: str, model: str, max_tokens: int, timeout_s: float
    ) -> Completion: ...


class HttpOpenAI:
    async def complete(self, *, system: str, prompt: str, model: str, max_tokens: int, timeout_s: float) -> Completion:
        key = os.getenv("OPENAI_API_KEY", "").strip()
        if not key:
            raise LLMError("no_configurado")
        try:
            async with httpx.AsyncClient(timeout=timeout_s, follow_redirects=False) as client:
                response = await client.post(
                    f"https://{HOST}/v1/responses",
                    headers={"authorization": f"Bearer {key}", "content-type": "application/json"},
                    json={
                        "model": model,
                        "instructions": system,
                        "input": prompt,
                        "max_output_tokens": max_tokens,
                    },
                )
        except httpx.TimeoutException as exc:
            raise LLMError("tiempo") from exc
        except httpx.HTTPError as exc:
            raise LLMError("red") from exc
        if response.status_code in {401, 403}:
            raise LLMError("credenciales")
        if response.status_code == 404:
            raise LLMError("modelo")
        if response.status_code == 429:
            raise LLMError("limite")
        if response.status_code != 200:
            raise LLMError("proveedor")
        return _completion(response.json(), model)


def _completion(data: object, model: str) -> Completion:
    if not isinstance(data, dict):
        raise LLMError("proveedor")
    text = str(data.get("output_text") or "")
    if not text:
        parts: list[str] = []
        for item in data.get("output") or []:
            if not isinstance(item, dict):
                continue
            for block in item.get("content") or []:
                if isinstance(block, dict) and block.get("type") in {"output_text", "text"}:
                    parts.append(str(block.get("text") or ""))
        text = "".join(parts)
    if not text.strip():
        raise LLMError("proveedor")
    usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
    return Completion(
        text=text[:8000],
        model=str(data.get("model") or model)[:64],
        input_tokens=int(usage.get("input_tokens") or 0),
        output_tokens=int(usage.get("output_tokens") or 0),
    )


async def _remote_ids() -> set[str] | None:
    """Identificadores que la cuenta puede usar. None si el listado no responde."""
    global _CACHE
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        return set()
    cached_at, cached = _CACHE
    if cached is not None and time.monotonic() - cached_at < _CACHE_S:
        return cached
    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=False) as client:
            response = await client.get(
                f"https://{HOST}/v1/models",
                headers={"authorization": f"Bearer {key}"},
            )
    except httpx.HTTPError:
        return None
    if response.status_code in {401, 403}:
        found: set[str] = set()
    elif response.status_code != 200:
        return None
    else:
        payload = response.json()
        rows = payload.get("data") if isinstance(payload, dict) else None
        found = {
            str(item.get("id"))
            for item in rows or []
            if isinstance(item, dict) and isinstance(item.get("id"), str) and _codex_like(item["id"])
        }
    _CACHE = (time.monotonic(), found)
    return found


def clear_model_cache() -> None:
    global _CACHE
    _CACHE = (0.0, None)


async def model_catalog() -> list[dict]:
    remote = await _remote_ids()
    rows: list[tuple[str, str]] = list(CODEX_MODELS)
    known = {item[0] for item in rows}
    if remote:
        rows.extend(
            (model_id, model_id) for model_id in sorted(remote) if model_id not in known and _codex_like(model_id)
        )
    key_ok = openai_configured() and remote != set()
    catalog: list[dict] = []
    for model_id, label in rows:
        on_account = remote is not None and model_id in remote
        available = key_ok and (model_id in known or on_account)
        catalog.append({"id": model_id, "label": label, "provider": "openai", "available": available})
    return catalog


_client: OpenAIClient | None = None


def openai_client() -> OpenAIClient:
    global _client
    if _client is None:
        _client = HttpOpenAI()
    return _client


def set_openai_client(client: OpenAIClient | None) -> None:
    """Solo para pruebas."""
    global _client
    _client = client
