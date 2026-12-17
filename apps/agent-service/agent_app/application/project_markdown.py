"""Markdown del expediente para el asistente. Sale del PEM, no de lo que escriba el cliente."""

from __future__ import annotations

from agent_app.application.premises import document_lines, started


def _cell(value: object, limit: int = 160) -> str:
    return " ".join(str(value or "").split())[:limit]


def project_markdown(pem: dict) -> str:
    project = pem.get("project") if isinstance(pem.get("project"), dict) else {}
    boards = pem.get("boards") if isinstance(pem.get("boards"), list) else []
    circuits = pem.get("circuits") if isinstance(pem.get("circuits"), list) else []
    lines = [
        f"# {_cell(project.get('name'), 200) or 'Proyecto'}",
        "",
        f"- Código: {_cell(project.get('code'), 40) or 'sin código'}",
        f"- Uso del edificio: {_cell(project.get('building_use'), 80) or 'sin definir'}",
        f"- Versión del modelo: {int(project.get('pem_version') or 0)}",
        "",
    ]
    premises = pem.get("premises") if isinstance(pem.get("premises"), dict) else {}
    if not circuits or started(premises):
        lines.extend(document_lines(premises))
    lines.extend(["## Cuadros y circuitos", ""])
    if not boards:
        lines.append("Sin cuadros.")
    for board in boards[:40]:
        if not isinstance(board, dict):
            continue
        lines.append(f"### {_cell(board.get('tag'), 20)} · {_cell(board.get('name'), 120)}")
        lines.append(
            f"- {_cell(board.get('voltage_v'), 8)} V · {_cell(board.get('phases'), 4)} fases · "
            f"tierra {_cell(board.get('earthing_system'), 8) or 'sin definir'}"
        )
        owned = [item for item in circuits if isinstance(item, dict) and item.get("board_id") == board.get("id")]
        if not owned:
            lines.append("- Sin circuitos.")
        for circuit in owned[:80]:
            section = circuit.get("section_mm2")
            protection = circuit.get("protection_a")
            lines.append(
                f"- `{_cell(circuit.get('tag'), 20)}` {_cell(circuit.get('description'), 160)}: "
                f"{_cell(circuit.get('power_w'), 12)} W, {_cell(circuit.get('length_m'), 12)} m, "
                f"sección {section if section is not None else 'pendiente'} mm², "
                f"protección {protection if protection is not None else 'pendiente'} A"
            )
        lines.append("")
    return "\n".join(lines)[:20000]
