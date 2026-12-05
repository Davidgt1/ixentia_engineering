"""Adaptador Menfis GO mock. El BC3 sintetico no esta certificado."""

from __future__ import annotations

from ixentia_parsers import parse_bc3


class MenfisGOAdapter:
    def import_bc3(self, content: str) -> dict:
        document = parse_bc3(content)
        return {
            "provider_mode": "MOCK",
            "mock": True,
            "full_validation": False,
            "total": document.total,
        }
