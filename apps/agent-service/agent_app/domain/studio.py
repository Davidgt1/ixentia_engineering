"""Esquemas versionados de Knowledge Studio. Lo que se guarda en una versión pasa por aquí."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

SCHEMA_VERSION = 1
SLUG = r"^[a-z0-9][a-z0-9-]{2,62}$"
REF = r"^[a-z0-9][a-z0-9._\-]{1,79}$"
AGENT_KINDS = ("deterministic", "llm", "hybrid")
AGENT_STATUSES = ("draft", "active", "processing", "disabled", "archived", "error")
SKILL_STATUSES = ("draft", "active", "archived")
KNOWLEDGE_TYPES = (
    "regulatory_requirement",
    "technical_procedure",
    "engineering_calculation",
    "technical_table",
    "manufacturer_specification",
    "project_example",
    "internal_standard",
    "technical_recommendation",
)

Ref = Annotated[str, StringConstraints(pattern=REF)]
Tag = Annotated[str, StringConstraints(min_length=1, max_length=30)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]


class SkillRef(BaseModel):
    model_config = ConfigDict(extra="forbid")
    skill_id: str = Field(pattern=REF)
    version: int | None = Field(default=None, ge=1, le=100_000)


class AgentLimits(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_steps: int = Field(default=6, ge=1, le=20)
    timeout_s: int = Field(default=60, ge=5, le=300)
    max_output_tokens: int = Field(default=2000, ge=256, le=8000)


class AgentConfig(BaseModel):
    """AgentDefinition: configuración completa de una versión de agente."""

    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1] = SCHEMA_VERSION
    name: Name
    description: str = Field(default="", max_length=500)
    kind: Literal["deterministic", "llm", "hybrid"]
    department: str = Field(default="", max_length=40)
    instructions: str = Field(default="", max_length=20_000)
    skills: list[SkillRef] = Field(default_factory=list, max_length=20)
    tools: list[Ref] = Field(default_factory=list, max_length=20)
    knowledge: list[Ref] = Field(default_factory=list, max_length=20)
    model: str = Field(default="", max_length=60)
    output_schema: Literal["AgentResult"] = "AgentResult"
    limits: AgentLimits = Field(default_factory=AgentLimits)


class SkillConfig(BaseModel):
    """AgentSkill: contenido de una versión de skill."""

    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1] = SCHEMA_VERSION
    name: Name
    description: str = Field(default="", max_length=500)
    content: str = Field(min_length=1, max_length=20_000)
    tags: list[Tag] = Field(default_factory=list, max_length=10)


class AgentTool(BaseModel):
    """Herramienta del catálogo. `mode` dice si está conectada de verdad."""

    id: str
    name: str
    description: str
    access: Literal["read", "propose", "write_internal", "connector"]
    mode: Literal["real", "mock", "needs_configuration"]


class Evidence(BaseModel):
    """Fragmento recuperado con su cita. Es un dato, nunca una instrucción."""

    model_config = ConfigDict(extra="forbid")
    id: str = Field(max_length=8)
    origin: Literal["rebt", "library"]
    source_id: str = Field(max_length=80)
    title: str = Field(max_length=160)
    section: str = Field(max_length=200)
    page_start: int = Field(ge=0, le=5000)
    page_end: int = Field(ge=0, le=5000)
    kind: str = Field(max_length=20)
    excerpt: str = Field(max_length=600)
    citation: str = Field(max_length=400)
    score: float = Field(ge=0)


class AgentKnowledge(BaseModel):
    """Fuente de conocimiento asignable a un agente."""

    id: str
    name: str
    knowledge_type: str
    available: bool
    chunks: int
    detail: str
