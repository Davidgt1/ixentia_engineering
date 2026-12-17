"""Ficheros que producen los agentes.

Caneco, ZWCAD/AutoCAD y Menfis no están conectados: sus ficheros llevan `mock` en el nombre y en el
contenido para que nadie los confunda con una salida real. El DXF sí es un DXF ASCII válido.
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone

from agent_app.application.electrical import CircuitCheck

MOCK_NOTICE = "MOCK: generado por Ixentia sin el software real. No usar como entregable."


@dataclass(frozen=True)
class ArtifactPayload:
    name: str
    kind: str
    media_type: str
    connector: str
    connector_mode: str
    content: str


def _xml(root: ET.Element) -> str:
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def caneco_input(pem: dict) -> ArtifactPayload:
    project = pem.get("project", {})
    root = ET.Element(
        "IxentiaCanecoExchange", {"schema": "ixentia-caneco-mock/1", "mock": "true", "generated": _stamp()}
    )
    ET.SubElement(root, "Notice").text = MOCK_NOTICE
    node = ET.SubElement(
        root,
        "Project",
        {"code": str(project.get("code", "")), "pemVersion": str(project.get("pem_version", 0))},
    )
    boards = {item["id"]: item for item in pem.get("boards", [])}
    for board in boards.values():
        board_node = ET.SubElement(
            node,
            "Board",
            {
                "id": board["id"],
                "tag": str(board.get("tag", "")),
                "voltage": str(board.get("voltage_v", "")),
                "phases": str(board.get("phases", "")),
                "earthing": str(board.get("earthing_system", "")),
            },
        )
        for circuit in pem.get("circuits", []):
            if circuit.get("board_id") != board["id"]:
                continue
            ET.SubElement(
                board_node,
                "Circuit",
                {
                    "id": circuit["id"],
                    "tag": str(circuit.get("tag", "")),
                    "description": str(circuit.get("description", ""))[:120],
                    "powerW": str(circuit.get("power_w", 0)),
                    "lengthM": str(circuit.get("length_m", 0)),
                    "voltage": str(circuit.get("voltage_v", "")),
                    "phases": str(circuit.get("phases", 1)),
                    "sectionMm2": "" if circuit.get("section_mm2") is None else str(circuit["section_mm2"]),
                    "protectionA": "" if circuit.get("protection_a") is None else str(circuit["protection_a"]),
                    "conductor": "Cu",
                },
            )
    return ArtifactPayload(
        name="caneco_entrada.mock.xml",
        kind="caneco_input",
        media_type="application/xml",
        connector="caneco-bt",
        connector_mode="mock",
        content=_xml(root),
    )


def caneco_result(pem: dict, checks: list[CircuitCheck]) -> ArtifactPayload:
    project = pem.get("project", {})
    root = ET.Element(
        "IxentiaMockCanecoResult",
        {"schema": "ixentia-caneco-mock/1", "mock": "true", "engine": "ixentia-estimacion", "generated": _stamp()},
    )
    ET.SubElement(root, "Notice").text = MOCK_NOTICE + " Resultado de la estimación interna, no de Caneco."
    node = ET.SubElement(root, "Project", {"code": str(project.get("code", ""))})
    for check in checks:
        ET.SubElement(
            node,
            "Circuit",
            {
                "id": check.circuit_id,
                "tag": check.tag,
                "ibA": f"{check.design_current_a:.2f}",
                "inA": str(check.protection_a or check.suggested_protection_a or ""),
                "sectionMm2": "" if check.section_mm2 is None else f"{check.section_mm2:g}",
                "requiredSectionMm2": "" if check.required_section_mm2 is None else f"{check.required_section_mm2:g}",
                "voltageDropPct": "" if check.voltage_drop_pct is None else f"{check.voltage_drop_pct:.3f}",
                "dropLimitPct": f"{check.drop_limit_pct:g}",
                "status": _circuit_status(check),
            },
        )
    return ArtifactPayload(
        name="caneco_resultado.mock.xml",
        kind="caneco_result",
        media_type="application/xml",
        connector="caneco-bt",
        connector_mode="mock",
        content=_xml(root),
    )


def _circuit_status(check: CircuitCheck) -> str:
    if not check.complete:
        return "incomplete"
    if check.section_mm2 is None or check.required_section_mm2 is None:
        return "pending"
    return "ok" if check.section_mm2 >= check.required_section_mm2 else "undersized"


def _dxf_pairs(*pairs: tuple[int, object]) -> list[str]:
    lines: list[str] = []
    for code, value in pairs:
        lines.append(str(code))
        lines.append(str(value))
    return lines


def _dxf_line(x1: float, y1: float, x2: float, y2: float, layer: str) -> list[str]:
    return _dxf_pairs((0, "LINE"), (8, layer), (10, x1), (20, y1), (30, 0), (11, x2), (21, y2), (31, 0))


def _dxf_text(x: float, y: float, height: float, value: str, layer: str) -> list[str]:
    clean = value.replace("\n", " ")[:120]
    return _dxf_pairs((0, "TEXT"), (8, layer), (10, x), (20, y), (30, 0), (40, height), (1, clean))


def unifilar_dxf(pem: dict) -> ArtifactPayload:
    project = pem.get("project", {})
    lines: list[str] = _dxf_pairs((0, "SECTION"), (2, "ENTITIES"))
    lines += _dxf_text(
        0, 60, 3.5, f"Esquema unifilar {project.get('code', '')} (PEM v{project.get('pem_version', 0)})", "TEXTO"
    )
    lines += _dxf_text(0, 54, 2.0, "Generado por Ixentia a partir del PEM. Revisar antes de emitir.", "TEXTO")
    y_offset = 0.0
    for board in pem.get("boards", []):
        circuits = [item for item in pem.get("circuits", []) if item.get("board_id") == board["id"]]
        width = max(40.0, 25.0 * len(circuits))
        lines += _dxf_line(0, 40 - y_offset, width, 40 - y_offset, "EMBARRADO")
        lines += _dxf_text(0, 42 - y_offset, 2.5, f"{board.get('tag', '')} {board.get('name', '')}", "TEXTO")
        for index, circuit in enumerate(circuits):
            x = 10 + index * 25
            top = 40 - y_offset
            lines += _dxf_line(x, top, x, top - 8, "CIRCUITOS")
            lines += _dxf_line(x - 2, top - 8, x + 2, top - 8, "PROTECCION")
            lines += _dxf_line(x + 2, top - 8, x + 2, top - 14, "PROTECCION")
            lines += _dxf_line(x + 2, top - 14, x - 2, top - 14, "PROTECCION")
            lines += _dxf_line(x - 2, top - 14, x - 2, top - 8, "PROTECCION")
            lines += _dxf_line(x, top - 14, x, top - 26, "CIRCUITOS")
            protection = circuit.get("protection_a")
            section = circuit.get("section_mm2")
            lines += _dxf_text(x + 3, top - 12, 1.8, f"{protection or '?'} A", "TEXTO")
            lines += _dxf_text(x - 4, top - 30, 1.8, str(circuit.get("tag", "")), "TEXTO")
            lines += _dxf_text(x - 4, top - 33, 1.5, f"{section or '?'} mm2 Cu", "TEXTO")
            lines += _dxf_text(x - 4, top - 36, 1.5, f"{circuit.get('power_w', 0)} W", "TEXTO")
        y_offset += 60
    lines += _dxf_pairs((0, "ENDSEC"), (0, "EOF"))
    return ArtifactPayload(
        name="unifilar.dxf",
        kind="cad_dxf",
        media_type="application/dxf",
        connector="internal-dxf",
        connector_mode="internal",
        content="\n".join(lines) + "\n",
    )


def unifilar_dwg_mock(pem: dict, dxf_name: str) -> ArtifactPayload:
    project = pem.get("project", {})
    body = {
        "format": "IXENTIA-MOCK-DWG",
        "mock": True,
        "notice": MOCK_NOTICE + " No es un DWG binario de Autodesk; abre el DXF adjunto.",
        "project": project.get("code", ""),
        "pem_version": project.get("pem_version", 0),
        "source_dxf": dxf_name,
        "boards": len(pem.get("boards", [])),
        "circuits": len(pem.get("circuits", [])),
        "generated": _stamp(),
    }
    return ArtifactPayload(
        name="unifilar.mock.dwg",
        kind="cad_dwg",
        media_type="application/octet-stream",
        connector="zwcad",
        connector_mode="mock",
        content="IXENTIA-MOCK-DWG\n" + json.dumps(body, ensure_ascii=False, indent=2) + "\n",
    )


MOCK_PRICES = {
    "cable_m_mm2": 0.32,
    "breaker_base": 18.0,
    "breaker_per_a": 0.45,
    "rcd": 62.0,
    "board": 240.0,
}


def measurement_lines(pem: dict) -> list[dict]:
    cables: dict[float, float] = {}
    breakers: dict[tuple[int, int], int] = {}
    for circuit in pem.get("circuits", []):
        section = circuit.get("section_mm2")
        length = float(circuit.get("length_m") or 0)
        phases = int(circuit.get("phases") or 1)
        if section and length:
            conductors = 5 if phases == 3 else 3
            cables[float(section)] = cables.get(float(section), 0.0) + length * conductors
        protection = circuit.get("protection_a")
        if protection:
            poles = 4 if phases == 3 else 2
            breakers[(int(protection), poles)] = breakers.get((int(protection), poles), 0) + 1
    lines = [
        {
            "code": f"CAB-{section:g}",
            "unit": "m",
            "description": f"Conductor Cu {section:g} mm2 H07V-K",
            "quantity": round(qty, 1),
        }
        for section, qty in sorted(cables.items())
    ]
    lines += [
        {
            "code": f"PIA-{rating}-{poles}P",
            "unit": "u",
            "description": f"Interruptor automático {poles}P {rating} A",
            "quantity": qty,
        }
        for (rating, poles), qty in sorted(breakers.items())
    ]
    boards = len(pem.get("boards", []))
    if boards:
        lines.append({"code": "DIF-40-30", "unit": "u", "description": "Diferencial 2P 40 A 30 mA", "quantity": boards})
        lines.append({"code": "CUADRO", "unit": "u", "description": "Envolvente de cuadro", "quantity": boards})
    return lines


def _price(line: dict) -> float:
    code = line["code"]
    if code.startswith("CAB-"):
        return round(MOCK_PRICES["cable_m_mm2"] * float(code[4:]) + 0.2, 2)
    if code.startswith("PIA-"):
        rating = int(code.split("-")[1])
        return round(MOCK_PRICES["breaker_base"] + MOCK_PRICES["breaker_per_a"] * rating, 2)
    if code.startswith("DIF-"):
        return MOCK_PRICES["rcd"]
    return MOCK_PRICES["board"]


def measurements_csv(lines: list[dict]) -> ArtifactPayload:
    rows = ["codigo;unidad;descripcion;cantidad"]
    rows += [f"{line['code']};{line['unit']};{line['description']};{line['quantity']}" for line in lines]
    return ArtifactPayload(
        name="mediciones.csv",
        kind="measurements",
        media_type="text/csv",
        connector="internal",
        connector_mode="internal",
        content="\n".join(rows) + "\n",
    )


def _bc3_text(value: str) -> str:
    return value.replace("|", "/").replace("~", "-").replace("\\", "/")[:120]


def budget_bc3(pem: dict, lines: list[dict]) -> tuple[ArtifactPayload, float]:
    project = pem.get("project", {})
    code = _bc3_text(str(project.get("code", "PROYECTO"))) or "PROYECTO"
    total = round(sum(_price(line) * float(line["quantity"]) for line in lines), 2)
    rows = [
        "~V|IXENTIA|FIEBDC-3/2020|Ixentia (precios mock)||ANSI|",
        "~K|\\2\\2\\3\\2\\2\\2\\2\\EUR\\|",
        f"~C|{code}##||{_bc3_text(str(project.get('name', '')))} - PRECIOS MOCK|{total:.2f}||0|",
        f"~D|{code}##|CAP01#\\1\\1\\|",
        f"~C|CAP01#||Instalación eléctrica BT|{total:.2f}||0|",
        "~D|CAP01#|" + "".join(f"{_bc3_text(line['code'])}\\1\\{line['quantity']}\\" for line in lines) + "|",
    ]
    for line in lines:
        rows.append(
            f"~C|{_bc3_text(line['code'])}|{line['unit']}|{_bc3_text(line['description'])}|{_price(line):.2f}||1|"
        )
    rows.append(f"~T|{code}##|{MOCK_NOTICE}|")
    return (
        ArtifactPayload(
            name="presupuesto.mock.bc3",
            kind="budget_bc3",
            media_type="text/plain",
            connector="menfis-go",
            connector_mode="mock",
            content="\r\n".join(rows) + "\r\n",
        ),
        total,
    )


def menfis_export(pem: dict, lines: list[dict], total: float) -> ArtifactPayload:
    project = pem.get("project", {})
    root = ET.Element("MenfisImport", {"schema": "ixentia-menfis-mock/1", "mock": "true", "generated": _stamp()})
    ET.SubElement(root, "Notice").text = MOCK_NOTICE
    budget = ET.SubElement(
        root, "Budget", {"code": str(project.get("code", "")), "currency": "EUR", "total": f"{total:.2f}"}
    )
    for line in lines:
        ET.SubElement(
            budget,
            "Item",
            {
                "code": line["code"],
                "unit": line["unit"],
                "quantity": str(line["quantity"]),
                "unitPrice": f"{_price(line):.2f}",
                "priceSource": "mock",
            },
        ).text = line["description"]
    return ArtifactPayload(
        name="menfis_importacion.mock.xml",
        kind="menfis_export",
        media_type="application/xml",
        connector="menfis-go",
        connector_mode="mock",
        content=_xml(root),
    )


def _premise(pem: dict, key: str) -> str:
    premises = pem.get("premises") if isinstance(pem.get("premises"), dict) else {}
    return " ".join(str(premises.get(key) or "").split())


def _yes(value: str) -> str:
    if value == "si":
        return "sí, aportado"
    if value == "no":
        return "no aportado"
    return "pendiente de completar por el ingeniero"


def technical_report(pem: dict, checks: list[CircuitCheck], citations: list[dict], total_w: int) -> ArtifactPayload:
    project = pem.get("project", {})
    premises = pem.get("premises") if isinstance(pem.get("premises"), dict) else {}
    pending = "pendiente de completar por el ingeniero"
    holder = _premise(pem, "holder") or pending
    author = _premise(pem, "author") or pending
    intent = _premise(pem, "intent") or f"instalación eléctrica en baja tensión para «{project.get('name', '')}»"
    place = _premise(pem, "place") or project.get("region") or "pendiente"
    use = project.get("building_use") or "pendiente de definir"
    if premises.get("use_note"):
        use = f"{use} · {premises.get('use_note')}"
    area = premises.get("area_m2")
    public = premises.get("public_area_m2")
    surfaces = pending
    if isinstance(area, (int, float)):
        surfaces = f"superficie útil {area:g} m²"
        if isinstance(public, (int, float)):
            surfaces += (
                f"; atención al público {public:g} m². La ocupación orientativa a 0,8 m² por persona "
                "no declara el cumplimiento de la ITC-BT-28"
            )
    factor = premises.get("simultaneity")
    contracted = ""
    if isinstance(factor, (int, float)) and not isinstance(factor, bool):
        contracted = (
            f" Coeficiente de simultaneidad indicado por el encargo: {factor:g}. "
            f"Cifra orientativa a contratar: {total_w * float(factor) / 1000:.2f} kW. "
            "No es un resultado del REBT; los circuitos se calculan con su potencia instalada."
        )
    out = [
        f"# Memoria técnica (borrador) — {project.get('code', '')}",
        "",
        "> Borrador generado por el agente de documentación a partir del PEM. Requiere revisión y firma. "
        "No declara que la instalación cumpla el REBT.",
        "",
        "## 1. Memoria descriptiva",
        f"- Titular de la instalación: {holder}.",
        f"- Objeto del proyecto: {intent}.",
        f"- Autor del proyecto: {author}.",
        f"- Emplazamiento: {place} ({project.get('country', '')}).",
        f"- Referencia catastral: {_premise(pem, 'cadastral_ref') or pending}.",
        "- Normativa aplicable: REBT e ITC complementarias; ver apartado 5.",
        f"- Uso del local: {use}.",
        f"- Superficies útiles y cálculo de aforo: {surfaces}.",
        f"- Versión del modelo (PEM): v{project.get('pem_version', 0)}.",
        "",
        "## 2. Descripción de la instalación",
        f"- Acometida, contratación y derivación individual: {pending}.",
        f"- Cuadros: {', '.join(item.get('tag', '') for item in pem.get('boards', [])) or 'sin definir'}.",
        f"- Potencia instalada: {total_w / 1000:.2f} kW (suma de circuitos, sin aplicar simultaneidad).{contracted}",
        f"- Distribución de iluminación: {_yes(_premise(pem, 'lighting'))}.",
        f"- Alumbrado de emergencia: {_yes(_premise(pem, 'emergency'))}.",
        f"- Planos de planta: {_yes(_premise(pem, 'plans'))}.",
        "- Protección contra contactos directos e indirectos: diferenciales de 30 mA donde corresponda "
        "(ITC-BT-24) y puesta a tierra justificada (ITC-BT-18).",
        "",
        "## 3. Cálculos justificativos",
        "- Caídas de tensión: 3 % alumbrado y 5 % demás usos en la instalación interior (ITC-BT-19, 2.2.2), "
        "compensables con la derivación individual.",
        "- Sobrecargas: Ib ≤ In ≤ Iz. Cortocircuito: poder de corte ≥ Icc máxima y disparo con Icc mínima; "
        "se verifican en el programa de cálculo.",
        "",
        "| Circuito | P (W) | L (m) | Ib (A) | In (A) | S (mm²) | ΔU (%) | Límite (%) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    by_id = {item["id"]: item for item in pem.get("circuits", [])}
    for check in checks:
        circuit = by_id.get(check.circuit_id, {})
        out.append(
            f"| {check.tag} | {circuit.get('power_w', 0)} | {circuit.get('length_m', 0)} | "
            f"{check.design_current_a:.2f} | {check.protection_a or '—'} | {check.section_mm2 or '—'} | "
            f"{'—' if check.voltage_drop_pct is None else f'{check.voltage_drop_pct:.2f}'} | {check.drop_limit_pct:g} |"
        )
    out += [
        "",
        "## 4. Documentos del expediente",
        "- Estudio de seguridad y salud, pliego de condiciones, presupuesto y planos (situación, alumbrado, "
        "fuerza y esquemas unifilares): pendientes de sus agentes o del ingeniero.",
        "",
        "## 5. Justificación normativa",
        "",
    ]
    for item in citations:
        out.append(f"- {item['itc']} {item['section']} (p. {item['page_start']}): {item['excerpt']}")
    out += [
        "",
        "## 6. Limitaciones",
        "- Cálculos de estimación preliminar con cos φ = 0,9 y γ = 48 m/Ω·mm²; la validación final se hace en Caneco.",
        "- La intensidad admisible es orientativa (ITC-BT-19, tabla 1, método B, PVC).",
    ]
    return ArtifactPayload(
        name="memoria_tecnica.md",
        kind="report",
        media_type="text/markdown",
        connector="internal",
        connector_mode="internal",
        content="\n".join(out) + "\n",
    )
