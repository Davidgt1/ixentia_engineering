"""Especialistas deterministas. Leen una instantánea del PEM y devuelven un `AgentResult`.

Ninguno escribe en el PEM: proponen cambios que una persona acepta o rechaza.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone

from agent_app.application import artifacts as files
from agent_app.application import electrical as calc
from agent_app.application.knowledge import KnowledgeBase
from agent_app.domain import validation as rules
from agent_app.domain.contracts import AgentResult, CitationOut, Finding, ProposedChange

AGENT_LABELS = {
    "requirements-engineer": "Requisitos",
    "regulations": "Normativa",
    "electrical-design": "Diseño eléctrico",
    "electrical-calculation": "Cálculo",
    "cad-unifilar": "CAD",
    "equipment": "Equipos",
    "measurement-engineer": "Mediciones",
    "budget-engineer": "Presupuesto",
    "documentation": "Documentación",
    "technical-qa": "QA",
    "revision-impact": "Impacto",
    "chief-engineer": "Ingeniero jefe",
}
DELIVERABLES_BY_AGENT = {
    "electrical-calculation": ["Cálculos justificativos"],
    "cad-unifilar": ["Esquema unifilar"],
    "measurement-engineer": ["Mediciones"],
    "budget-engineer": ["Presupuesto"],
    "documentation": ["Memoria técnica"],
}


@dataclass
class TaskContext:
    task_id: str
    project_id: str
    pem: dict
    kb: KnowledgeBase
    prior: dict[str, AgentResult] = field(default_factory=dict)
    statuses: dict[str, str] = field(default_factory=dict)
    changes: list[dict] = field(default_factory=list)
    instruction: str = ""


@dataclass
class SpecialistOutput:
    result: AgentResult
    files: list[files.ArtifactPayload] = field(default_factory=list)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _result(ctx: TaskContext, agent_id: str, summary: str, **values) -> AgentResult:
    findings: list[Finding] = values.pop("findings", [])
    blocking = values.pop("blocking_issues", []) + [item.message for item in findings if item.severity == "blocking"]
    open_questions = values.pop("open_questions", [])
    status = "blocked" if blocking else "needs_input" if open_questions else "completed"
    proposals: list[ProposedChange] = values.get("proposed_changes", [])
    return AgentResult(
        task_id=ctx.task_id,
        project_id=ctx.project_id,
        agent_id=agent_id,
        status=values.pop("status", status),
        summary=summary[:2000],
        findings=findings[:200],
        blocking_issues=blocking[:50],
        open_questions=open_questions[:50],
        downstream_impact=values.pop("downstream_impact", sorted(rules.downstream(agent_id)) if proposals else []),
        confidence=values.pop("confidence", 0.7),
        provider_mode="deterministic",
        pem_version=int(ctx.pem.get("project", {}).get("pem_version", 0)),
        created_at=_now(),
        risks=values.pop("risks", [item.message for item in findings if item.severity in {"error", "blocking"}][:10]),
        recommended_actions=values.pop(
            "recommended_actions",
            ["Revisar y aceptar o rechazar las propuestas."] if proposals else ["Revisar el resultado y verificarlo."],
        ),
        **values,
    )


def _cite(ctx: TaskContext, query: str, itc: str, limit: int = 1) -> list[CitationOut]:
    return [CitationOut(**item.as_dict()) for item in ctx.kb.search(query, itc=itc, limit=limit)]


def _circuits(ctx: TaskContext) -> list[dict]:
    return list(ctx.pem.get("circuits", []))


def _building_use(ctx: TaskContext) -> str:
    return str(ctx.pem.get("project", {}).get("building_use", ""))


def _checks(ctx: TaskContext) -> list[calc.CircuitCheck]:
    return [calc.check_circuit(item, _building_use(ctx)) for item in _circuits(ctx)]


def requirements(ctx: TaskContext) -> SpecialistOutput:
    project = ctx.pem.get("project", {})
    findings: list[Finding] = []
    questions: list[str] = []
    if not project.get("building_use"):
        questions.append("¿Cuál es el uso del edificio (vivienda, oficinas, comercial, pública concurrencia…)?")
    if not project.get("region"):
        questions.append("¿En qué comunidad autónoma está la instalación? Cambia la tramitación.")
    if not ctx.pem.get("boards"):
        questions.append("No hay cuadros definidos. ¿Cuál es el cuadro general y su tensión?")
    if str(project.get("building_use", "")).strip().lower() in calc.OCCUPANCY_USES:
        findings.append(
            Finding(
                code="REQ_OCCUPANCY",
                severity="warning",
                message=(
                    "Comprobar la ocupación con la superficie útil: a razón de 1 persona por cada "
                    f"{calc.OCCUPANCY_M2_PER_PERSON:g} m², más de {calc.OCCUPANCY_LIMIT} personas lo hace "
                    "local de pública concurrencia (ITC-BT-28, 1)."
                ),
            )
        )
    for circuit in _circuits(ctx):
        if not circuit.get("power_w"):
            findings.append(
                Finding(
                    code="REQ_POWER",
                    severity="warning",
                    message=f"{circuit['tag']}: falta la potencia.",
                    target_id=circuit["id"],
                )
            )
        if not circuit.get("length_m"):
            findings.append(
                Finding(
                    code="REQ_LENGTH",
                    severity="warning",
                    message=f"{circuit['tag']}: falta la longitud.",
                    target_id=circuit["id"],
                )
            )
    total = calc.total_power_w(ctx.pem)
    needed, reason = calc.needs_project(str(project.get("building_use", "")), total)
    findings.append(
        Finding(
            code="REQ_PROJECT",
            severity="info",
            message=("Necesita proyecto. " if needed else "Basta memoria técnica de diseño. ") + reason,
        )
    )
    return SpecialistOutput(
        _result(
            ctx,
            "requirements-engineer",
            f"{len(ctx.pem.get('boards', []))} cuadros y {len(_circuits(ctx))} circuitos; "
            f"potencia instalada {total / 1000:.2f} kW.",
            findings=findings,
            open_questions=questions,
            citations=_cite(ctx, "instalaciones que precisan proyecto potencia", "ITC-BT-04"),
            evidence=[f"PEM v{project.get('pem_version', 0)}"],
            assumptions=["La potencia instalada es la suma de circuitos, sin simultaneidad."],
        )
    )


ITC_BY_USE = {
    "vivienda": [
        ("ITC-BT-10", "previsión de cargas electrificación"),
        ("ITC-BT-25", "circuitos independientes C1 C2 C3"),
    ],
    "viviendas": [
        ("ITC-BT-10", "previsión de cargas electrificación"),
        ("ITC-BT-25", "circuitos independientes C1 C2 C3"),
        ("ITC-BT-14", "línea general de alimentación caída de tensión"),
    ],
    "oficinas": [("ITC-BT-10", "carga locales comerciales y oficinas vatios por metro cuadrado")],
    "comercial": [("ITC-BT-10", "carga locales comerciales y oficinas vatios por metro cuadrado")],
}
ITC_PUBLIC = [
    ("ITC-BT-28", "campo de aplicación locales de pública concurrencia bares restaurantes"),
    ("ITC-BT-28", "alumbrado de evacuación una hora iluminancia lux"),
]
KIND_LABELS = {"obligation": "obligación", "recommendation": "recomendación", "informative": "informativo"}
ITC_ALWAYS = [
    ("ITC-BT-19", "caída de tensión máxima instalaciones interiores"),
    ("ITC-BT-24", "diferencial 30 mA protección complementaria"),
    ("ITC-BT-18", "resistencia de las tomas de tierra valor tal que tensión de contacto superior a 24 V 50 V"),
    ("ITC-BT-15", "caída de tensión máxima admisible derivación individual contadores totalmente concentrados"),
]


def regulations(ctx: TaskContext) -> SpecialistOutput:
    use = _building_use(ctx).strip().lower()
    targets = ITC_ALWAYS + ITC_BY_USE.get(use, []) + (ITC_PUBLIC if use in calc.PUBLIC_USES else [])
    citations: list[CitationOut] = []
    for itc, query in targets:
        citations += _cite(ctx, query, itc)
    findings = [
        Finding(
            code="NORM_APPLIES",
            severity="info",
            message=f"{item.itc} {item.section} ({KIND_LABELS[item.kind]}).",
        )
        for item in citations
    ]
    warnings = []
    questions = []
    if not ctx.kb.available:
        warnings.append("El índice normativo no está disponible: no hay citas.")
    if not use:
        questions.append("Sin uso del edificio solo se aplican las ITC generales.")
    return SpecialistOutput(
        _result(
            ctx,
            "regulations",
            f"{len(citations)} referencias del REBT aplicables ({ctx.kb.edition or 'sin edición'}).",
            findings=findings,
            citations=citations[:30],
            warnings=warnings + ["Fuente marcada como vigente pendiente de verificar contra el BOE."],
            open_questions=questions,
            evidence=[ctx.kb.document] if ctx.kb.available else [],
            assumptions=["Solo se consulta el REBT; CTE, RITE y normas UNE no están ingeridos."],
            confidence=0.75 if citations else 0.2,
        )
    )


def _proposal(
    check: calc.CircuitCheck, operation: str, field_name: str, before, after, reason: str, risk: str, agent_id: str
) -> ProposedChange:
    return ProposedChange(
        operation=operation,
        target_id=check.circuit_id,
        target_label=check.tag,
        field=field_name,
        before=before,
        after=after,
        reason=reason,
        risk=risk,
        affected_deliverables=sorted(
            {name for key in rules.downstream(agent_id) for name in DELIVERABLES_BY_AGENT.get(key, [])}
        ),
    )


def design(ctx: TaskContext) -> SpecialistOutput:
    proposals: list[ProposedChange] = []
    findings: list[Finding] = []
    for check in _checks(ctx):
        if check.design_current_a <= 0:
            findings.append(
                Finding(
                    code="DES_NO_LOAD",
                    severity="warning",
                    message=f"{check.tag}: sin carga, no se dimensiona.",
                    target_id=check.circuit_id,
                )
            )
            continue
        if check.suggested_protection_a is None:
            findings.append(
                Finding(
                    code="DES_TOO_BIG",
                    severity="error",
                    message=f"{check.tag}: Ib {check.design_current_a} A fuera de la gama de protecciones.",
                    target_id=check.circuit_id,
                )
            )
            continue
        if check.protection_a is None or check.protection_a < check.design_current_a:
            proposals.append(
                _proposal(
                    check,
                    "set_circuit_protection",
                    "protection_a",
                    check.protection_a,
                    check.suggested_protection_a,
                    f"Ib = {check.design_current_a} A; se propone In = {check.suggested_protection_a} A (Ib ≤ In).",
                    "medium",
                    "electrical-design",
                )
            )
    for board in ctx.pem.get("boards", []):
        if not any(item.get("board_id") == board["id"] for item in _circuits(ctx)):
            findings.append(
                Finding(code="DES_EMPTY_BOARD", severity="warning", message=f"Cuadro {board.get('tag')} sin circuitos.")
            )
    return SpecialistOutput(
        _result(
            ctx,
            "electrical-design",
            f"{len(proposals)} protecciones propuestas para {len(_circuits(ctx))} circuitos.",
            findings=findings,
            proposed_changes=proposals,
            citations=_cite(ctx, "diferencial 30 mA protección complementaria", "ITC-BT-24"),
            assumptions=[f"cos φ = {calc.COS_PHI} cuando no hay dato.", "Curva C para todos los automáticos."],
        )
    )


def calculation(ctx: TaskContext) -> SpecialistOutput:
    proposals: list[ProposedChange] = []
    findings: list[Finding] = []
    checks = _checks(ctx)
    for check in checks:
        if not check.complete:
            findings.append(
                Finding(
                    code="CALC_INCOMPLETE",
                    severity="warning",
                    message=f"{check.tag}: faltan potencia o longitud.",
                    target_id=check.circuit_id,
                )
            )
            continue
        if check.required_section_mm2 is None:
            findings.append(
                Finding(
                    code="CALC_NO_SECTION",
                    severity="error",
                    message=f"{check.tag}: ninguna sección normalizada cumple; revisar trazado.",
                    target_id=check.circuit_id,
                )
            )
            continue
        if check.section_mm2 is None or check.section_mm2 < check.required_section_mm2:
            proposals.append(
                _proposal(
                    check,
                    "set_circuit_section",
                    "section_mm2",
                    check.section_mm2,
                    check.required_section_mm2,
                    f"Con In {check.protection_a or check.suggested_protection_a} A "
                    f"y límite {check.drop_limit_pct:g} % "
                    f"(ITC-BT-19 2.2.2) la sección mínima es {check.required_section_mm2:g} mm².",
                    "high" if check.section_mm2 else "medium",
                    "electrical-calculation",
                )
            )
        else:
            findings.append(
                Finding(
                    code="CALC_OK",
                    severity="info",
                    message=f"{check.tag}: ΔU {check.voltage_drop_pct:.2f} % ≤ {check.drop_limit_pct:g} %.",
                    target_id=check.circuit_id,
                )
            )
    return SpecialistOutput(
        _result(
            ctx,
            "electrical-calculation",
            f"Estimación de {len(checks)} circuitos: {len(proposals)} secciones a revisar.",
            findings=findings,
            proposed_changes=proposals,
            citations=_cite(ctx, "caída de tensión máxima instalaciones interiores alumbrado", "ITC-BT-19"),
            warnings=["Caneco no está conectado: la entrada y el resultado son XML mock."],
            assumptions=["γ = 48 m/Ω·mm² (Cu 70 ºC).", "Intensidad admisible orientativa, método B PVC."],
        ),
        [files.caneco_input(ctx.pem), files.caneco_result(ctx.pem, checks)],
    )


def cad(ctx: TaskContext) -> SpecialistOutput:
    dxf = files.unifilar_dxf(ctx.pem)
    missing = [item["tag"] for item in _circuits(ctx) if not item.get("section_mm2") or not item.get("protection_a")]
    findings = [
        Finding(
            code="CAD_MISSING_DATA",
            severity="warning",
            message=f"{tag}: el unifilar muestra «?» por falta de sección o protección.",
        )
        for tag in missing
    ]
    return SpecialistOutput(
        _result(
            ctx,
            "cad-unifilar",
            f"Unifilar con {len(ctx.pem.get('boards', []))} cuadros y {len(_circuits(ctx))} circuitos.",
            findings=findings,
            warnings=["ZWCAD/AutoCAD no está conectado: el DWG es un mock; el DXF es real."],
        ),
        [dxf, files.unifilar_dwg_mock(ctx.pem, dxf.name)],
    )


def equipment(ctx: TaskContext) -> SpecialistOutput:
    findings: list[Finding] = []
    listed = {str(item.get("asset_type", "")).lower() for item in ctx.pem.get("equipment", [])}
    needed = files.measurement_lines(ctx.pem)
    breakers = [line for line in needed if line["code"].startswith("PIA-")]
    for line in breakers:
        findings.append(
            Finding(code="EQ_BREAKER", severity="info", message=f"{line['quantity']} × {line['description']}")
        )
    if ctx.pem.get("boards") and "rcd" not in listed and "diferencial" not in listed:
        findings.append(
            Finding(
                code="EQ_RCD",
                severity="warning",
                message="No hay diferenciales en el listado de equipos; ITC-BT-24 exige 30 mA en circuitos de tomas.",
            )
        )
    return SpecialistOutput(
        _result(
            ctx,
            "equipment",
            f"{sum(line['quantity'] for line in breakers)} automáticos derivados del PEM.",
            findings=findings,
            citations=_cite(ctx, "diferencial 30 mA protección complementaria", "ITC-BT-24"),
            assumptions=["Fabricante y modelo pendientes de selección."],
        )
    )


def measurements(ctx: TaskContext) -> SpecialistOutput:
    lines = files.measurement_lines(ctx.pem)
    findings = [
        Finding(code="MED_LINE", severity="info", message=f"{line['code']}: {line['quantity']} {line['unit']}")
        for line in lines
    ]
    missing = [item["tag"] for item in _circuits(ctx) if not item.get("section_mm2")]
    if missing:
        findings.append(
            Finding(
                code="MED_NO_SECTION",
                severity="warning",
                message=f"Sin sección, no se mide el cable de: {', '.join(missing[:10])}.",
            )
        )
    return SpecialistOutput(
        _result(ctx, "measurement-engineer", f"{len(lines)} partidas medidas desde el PEM.", findings=findings),
        [files.measurements_csv(lines)],
    )


def budget(ctx: TaskContext) -> SpecialistOutput:
    lines = files.measurement_lines(ctx.pem)
    bc3, total = files.budget_bc3(ctx.pem, lines)
    return SpecialistOutput(
        _result(
            ctx,
            "budget-engineer",
            f"Presupuesto de {len(lines)} partidas: {total:.2f} EUR con precios mock.",
            findings=[Finding(code="BUD_TOTAL", severity="info", message=f"Total {total:.2f} EUR (precios mock).")],
            warnings=["Menfis no está conectado: precios y fichero de importación son mock."],
        ),
        [bc3, files.menfis_export(ctx.pem, lines, total)],
    )


def documentation(ctx: TaskContext) -> SpecialistOutput:
    citations = ctx.prior.get("regulations").citations if "regulations" in ctx.prior else []
    if not citations:
        citations = _cite(ctx, "caída de tensión máxima instalaciones interiores", "ITC-BT-19") + _cite(
            ctx, "diferencial 30 mA protección complementaria", "ITC-BT-24"
        )
    report = files.technical_report(
        ctx.pem, _checks(ctx), [item.model_dump() for item in citations], calc.total_power_w(ctx.pem)
    )
    return SpecialistOutput(
        _result(
            ctx,
            "documentation",
            f"Borrador de memoria técnica con {len(citations)} citas.",
            citations=citations[:30],
            warnings=["Borrador en Markdown; la exportación a DOCX/PDF no está implementada."],
        ),
        [report],
    )


def qa(ctx: TaskContext) -> SpecialistOutput:
    findings: list[Finding] = []
    for check in _checks(ctx):
        if check.section_mm2 is None:
            findings.append(
                Finding(
                    code="QA_NO_SECTION",
                    severity="error",
                    message=f"{check.tag}: sin sección.",
                    target_id=check.circuit_id,
                )
            )
        if check.protection_a is None:
            findings.append(
                Finding(
                    code="QA_NO_PROTECTION",
                    severity="error",
                    message=f"{check.tag}: sin protección.",
                    target_id=check.circuit_id,
                )
            )
        if check.protection_a and check.iz_a is not None and check.protection_a > check.iz_a:
            findings.append(
                Finding(
                    code="QA_PROTECTION_EXCEEDS_CABLE",
                    severity="blocking",
                    message=(
                        f"{check.tag}: In {check.protection_a} A > Iz {check.iz_a:g} A de {check.section_mm2:g} mm²; "
                        "el cable queda sin proteger."
                    ),
                    target_id=check.circuit_id,
                )
            )
        if check.protection_a and check.design_current_a > check.protection_a:
            findings.append(
                Finding(
                    code="QA_UNDERSIZED_PROTECTION",
                    severity="blocking",
                    message=f"{check.tag}: Ib {check.design_current_a} A > In {check.protection_a} A.",
                    target_id=check.circuit_id,
                )
            )
        if check.voltage_drop_pct is not None and check.voltage_drop_pct > check.drop_limit_pct:
            findings.append(
                Finding(
                    code="QA_VOLTAGE_DROP",
                    severity="error",
                    message=f"{check.tag}: ΔU {check.voltage_drop_pct:.2f} % > {check.drop_limit_pct:g} %.",
                    target_id=check.circuit_id,
                )
            )
    for agent_id, prior in ctx.prior.items():
        if prior.pem_version and prior.pem_version != int(ctx.pem.get("project", {}).get("pem_version", 0)):
            findings.append(
                Finding(
                    code="QA_STALE_RESULT",
                    severity="warning",
                    message=f"{AGENT_LABELS.get(agent_id, agent_id)} trabajó sobre otra versión del PEM.",
                )
            )
    if not ctx.pem.get("deliverables"):
        findings.append(
            Finding(code="QA_NO_DELIVERABLES", severity="warning", message="No hay entregables registrados.")
        )
    errors = sum(1 for item in findings if item.severity in {"error", "blocking"})
    return SpecialistOutput(
        _result(
            ctx,
            "technical-qa",
            f"QA: {errors} incidencias graves y {len(findings) - errors} avisos.",
            findings=findings,
            confidence=0.8,
        )
    )


def impact(ctx: TaskContext) -> SpecialistOutput:
    findings: list[Finding] = []
    affected: set[str] = set()
    for change in ctx.changes[:20]:
        for agent_id in ("electrical-calculation", *sorted(rules.downstream("electrical-calculation"))):
            affected.add(agent_id)
        findings.append(
            Finding(
                code="IMP_CHANGE",
                severity="info",
                message=(
                    f"v{change.get('version')}: {change.get('operation')} "
                    f"{change.get('before')} → {change.get('after')}"
                ),
                target_id=change.get("target_id"),
            )
        )
    outdated = [name for name, status in ctx.statuses.items() if status == rules.OUTDATED]
    for name in outdated:
        findings.append(
            Finding(
                code="IMP_OUTDATED",
                severity="warning",
                message=f"{AGENT_LABELS.get(name, name)} está desactualizado y debe repetirse.",
            )
        )
    deliverables = sorted({name for key in affected for name in DELIVERABLES_BY_AGENT.get(key, [])})
    return SpecialistOutput(
        _result(
            ctx,
            "revision-impact",
            f"{len(ctx.changes)} cambios en el PEM; {len(outdated)} departamentos desactualizados.",
            findings=findings,
            downstream_impact=sorted(affected | set(outdated))[:20],
            evidence=[f"Entregables afectados: {', '.join(deliverables)}"] if deliverables else [],
        )
    )


def chief(ctx: TaskContext) -> SpecialistOutput:
    blocking = [
        f"{AGENT_LABELS.get(key, key)}: {issue}" for key, item in ctx.prior.items() for issue in item.blocking_issues
    ]
    pending = [
        AGENT_LABELS[item.agent_id]
        for item in rules.DEPARTMENTS
        if item.agent_id != "chief-engineer" and ctx.statuses.get(item.agent_id) != rules.APPROVED
    ]
    proposals = sum(len(item.proposed_changes) for item in ctx.prior.values())
    questions = [question for item in ctx.prior.values() for question in item.open_questions]
    verdict = "No apto para emisión" if blocking or pending else "Listo para revisión final"
    return SpecialistOutput(
        _result(
            ctx,
            "chief-engineer",
            f"{verdict}. {len(blocking)} bloqueos, {proposals} propuestas abiertas, "
            f"{len(pending)} departamentos sin verificar.",
            findings=[Finding(code="CHIEF_PENDING", severity="warning", message=f"Sin verificar: {', '.join(pending)}")]
            if pending
            else [],
            blocking_issues=blocking[:50],
            open_questions=questions[:50],
            status="blocked" if blocking else "completed",
            recommended_actions=["Resolver bloqueos de QA.", "Verificar cada departamento."]
            if blocking or pending
            else ["Firmar y emitir."],
        )
    )


SPECIALISTS: dict[str, Callable[[TaskContext], SpecialistOutput]] = {
    "requirements-engineer": requirements,
    "regulations": regulations,
    "electrical-design": design,
    "electrical-calculation": calculation,
    "cad-unifilar": cad,
    "equipment": equipment,
    "measurement-engineer": measurements,
    "budget-engineer": budget,
    "documentation": documentation,
    "technical-qa": qa,
    "revision-impact": impact,
    "chief-engineer": chief,
}
