"""Contratos comunes de los agentes. Todo lo que produce un especialista pasa por aquí."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

TASK_STATES = (
    "not_started",
    "queued",
    "running",
    "waiting_for_input",
    "proposed",
    "pending_review",
    "verified",
    "rejected",
    "needs_rerun",
    "blocked",
    "failed",
    "cancelled",
)
TERMINAL_STATES = {"proposed", "pending_review", "verified", "rejected", "blocked", "failed", "cancelled"}
PROPOSAL_STATES = ("proposed", "accepted", "rejected", "applied", "failed", "superseded")
OPERATIONS = ("set_circuit_power", "set_circuit_length", "set_circuit_section", "set_circuit_protection")


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(max_length=60)
    severity: str = Field(pattern="^(info|warning|error|blocking)$")
    message: str = Field(max_length=500)
    target_id: str | None = Field(default=None, max_length=36)


class CitationOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_id: str = Field(max_length=80)
    document: str = Field(max_length=200)
    edition: str = Field(max_length=120)
    itc: str = Field(max_length=20)
    itc_title: str = Field(max_length=160)
    section: str = Field(max_length=160)
    page_start: int = Field(ge=0, le=5000)
    page_end: int = Field(ge=0, le=5000)
    excerpt: str = Field(max_length=500)
    kind: str = Field(pattern="^(obligation|recommendation|informative)$")
    score: float = Field(ge=0)


class ProposedChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    operation: str = Field(pattern="^(" + "|".join(OPERATIONS) + ")$")
    target_id: str = Field(min_length=36, max_length=36)
    target_label: str = Field(max_length=120)
    field: str = Field(max_length=40)
    before: float | int | None
    after: float | int
    reason: str = Field(max_length=500)
    risk: str = Field(pattern="^(low|medium|high)$")
    affected_deliverables: list[str] = Field(default_factory=list, max_length=20)


class ArtifactRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(max_length=36)
    name: str = Field(max_length=120)
    kind: str = Field(max_length=40)
    media_type: str = Field(max_length=80)
    connector: str = Field(max_length=40)
    connector_mode: str = Field(pattern="^(mock|connected|needs_configuration|unsupported_version|error|internal)$")
    size: int = Field(ge=0)


class AgentResult(BaseModel):
    """Salida de un especialista. También sirve como `output` de un `AgentRun`."""

    model_config = ConfigDict(extra="forbid")
    task_id: str = Field(max_length=36)
    project_id: str = Field(max_length=36)
    agent_id: str = Field(max_length=80)
    status: str = Field(pattern="^(completed|needs_input|blocked|failed)$")
    summary: str = Field(min_length=1, max_length=2000)
    findings: list[Finding] = Field(default_factory=list, max_length=200)
    proposed_changes: list[ProposedChange] = Field(default_factory=list, max_length=100)
    evidence: list[str] = Field(default_factory=list, max_length=100)
    citations: list[CitationOut] = Field(default_factory=list, max_length=30)
    artifacts: list[ArtifactRef] = Field(default_factory=list, max_length=20)
    assumptions: list[str] = Field(default_factory=list, max_length=50)
    open_questions: list[str] = Field(default_factory=list, max_length=50)
    warnings: list[str] = Field(default_factory=list, max_length=50)
    blocking_issues: list[str] = Field(default_factory=list, max_length=50)
    downstream_impact: list[str] = Field(default_factory=list, max_length=20)
    requires_human_review: bool = True
    risks: list[str] = Field(default_factory=list, max_length=50)
    recommended_actions: list[str] = Field(default_factory=list, max_length=50)
    approval_required: bool = True
    confidence: float = Field(ge=0, le=1)
    provider_mode: str = Field(pattern="^(deterministic|mock|claude)$")
    pem_version: int = Field(ge=0)
    created_at: datetime
