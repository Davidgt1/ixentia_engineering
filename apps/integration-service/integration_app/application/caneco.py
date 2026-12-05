"""Adaptador Caneco en modo MOCK. No acepta resultados enviados por el cliente."""

from __future__ import annotations

from ixentia_sdk.http import assert_destination_allowed

ALLOWED_HOSTS = {"mock-vendor-service"}


class CanecoBTAdapter:
    provider_mode = "MOCK"

    def submit(self, project_code: str, callback_url: str | None = None) -> dict:
        if callback_url:
            assert_destination_allowed(callback_url, ALLOWED_HOSTS)
        return {
            "project_code": project_code,
            "provider_mode": self.provider_mode,
            "mock": True,
            "electrically_valid": False,
            "warning": "Resultado sintetico. No es una validacion electrica.",
            "circuits": [{"tag": "C1", "status": "incomplete"}],
        }
