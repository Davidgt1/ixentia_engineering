"""Biblioteca de conocimiento por tenant: tipos, estados y esquemas versionados."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

METADATA_SCHEMA_VERSION = 1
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
KnowledgeType = Literal[
    "regulatory_requirement",
    "technical_procedure",
    "engineering_calculation",
    "technical_table",
    "manufacturer_specification",
    "project_example",
    "internal_standard",
    "technical_recommendation",
]
STATUSES = ("uploaded", "pending", "processing", "processed", "partial", "failed", "archived")
SEARCHABLE = ("processed", "partial")
EXTENSIONS = ("pdf", "md", "txt", "json")

Tag = Annotated[str, StringConstraints(min_length=1, max_length=30, pattern=r"^[\w .\-áéíóúñü]+$")]


class LibraryMetadata(BaseModel):
    """Metadatos que da quien sube el documento. Se guardan con su versión de esquema."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    schema_version: Literal[1] = METADATA_SCHEMA_VERSION
    title: str = Field(min_length=3, max_length=160)
    knowledge_type: KnowledgeType
    source: str = Field(default="", max_length=160)
    edition: str = Field(default="", max_length=80)
    description: str = Field(default="", max_length=500)
    tags: list[Tag] = Field(default_factory=list, max_length=10)


class ExtractionReport(BaseModel):
    """Lo que salió del procesado. Se guarda con el documento."""

    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1] = 1
    pages: int = 0
    image_only_pages: list[int] = Field(default_factory=list)
    tables: int = 0
    sections: int = 0
    chunks: int = 0
    characters: int = 0
    warnings: list[str] = Field(default_factory=list)


class LibraryDocumentOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    title: str
    knowledge_type: str
    original_name: str
    extension: str
    size_bytes: int
    sha256: str
    status: str
    version: int
    replaces_id: str | None
    metadata: LibraryMetadata
    report: ExtractionReport | None
    error: str
    created_at: str
    processed_at: str | None


class LibraryChunkOut(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ordinal: int
    kind: str
    section: str
    page_start: int
    page_end: int
    text: str


class LibraryHit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: str
    title: str
    knowledge_type: str
    edition: str
    section: str
    page_start: int
    page_end: int
    kind: str
    excerpt: str
    score: float
    citation: str


class LibraryStats(BaseModel):
    model_config = ConfigDict(extra="forbid")
    documents: int
    by_status: dict[str, int]
    by_type: dict[str, int]
    chunks: int
