"""Adaptador ZWCAD mock. Un DXF sintetico no es electricamente valido."""

from __future__ import annotations

DXF = "0\nSECTION\n2\nHEADER\n999\nMOCK ONLY\n0\nENDSEC\n0\nEOF\n"


class ZWCADAdapter:
    def export_unifilar(self, drawing_number: str) -> tuple[str, bool]:
        if not drawing_number.strip():
            raise ValueError("plano")
        return DXF, False
