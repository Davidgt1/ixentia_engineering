"""Carga de claves PEM. La privada solo vive en identity-service."""

from __future__ import annotations

import os
from pathlib import Path


def _from_env_or_file(env_name: str, path_name: str) -> str:
    raw = os.getenv(env_name, "").strip()
    if raw:
        if os.getenv("ENV") == "prod":
            raise RuntimeError(f"{env_name} no esta permitido cuando ENV=prod")
        return raw.replace("\\n", "\n")
    path = os.getenv(path_name, "").strip()
    if not path:
        raise RuntimeError(f"falta {path_name}")
    return Path(path).read_text(encoding="utf-8")


def load_public_key() -> str:
    return _from_env_or_file("JWT_PUBLIC_KEY", "JWT_PUBLIC_KEY_PATH")


def load_private_key() -> str:
    return _from_env_or_file("JWT_PRIVATE_KEY", "JWT_PRIVATE_KEY_PATH")
