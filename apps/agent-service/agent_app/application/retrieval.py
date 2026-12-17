"""Recuperación combinada: índice del REBT y biblioteca del tenant, fusionados por rango recíproco.

Es búsqueda léxica (BM25 en el REBT, FTS de PostgreSQL en la biblioteca). No hay embeddings.
Cada fragmento lleva su cita ya formada; el agente no puede inventar otra.
"""

from __future__ import annotations

import re

from agent_app.application.knowledge import default_knowledge
from agent_app.application.library_client import LibraryUnavailable, library_source
from agent_app.domain.studio import Evidence

REBT_SOURCE = "rebt-boe-codigo-326"
LIBRARY_PREFIX = "doc."
RRF_K = 60
NUMBERED = re.compile(r"^\d+(?:\.\d+)*\.?$")


def library_ref(document_id: str) -> str:
    return f"{LIBRARY_PREFIX}{document_id}"


def library_ids(sources: list[str]) -> list[str]:
    return [item[len(LIBRARY_PREFIX) :] for item in sources if item.startswith(LIBRARY_PREFIX)]


def rebt_citation(itc: str, section: str, page: int) -> str:
    first = section.split(" ")[0] if section else ""
    apartado = first.rstrip(".") if NUMBERED.match(first) else (section or "sin apartado")
    return f"Fuente: REBT — {itc} — Apartado {apartado} — Página {page}"


def _rebt(query: str, limit: int) -> list[Evidence]:
    kb = default_knowledge()
    if not kb.available:
        return []
    return [
        Evidence(
            id="",
            origin="rebt",
            source_id=REBT_SOURCE,
            title=f"REBT — {hit.itc}",
            section=hit.section[:200],
            page_start=hit.page_start,
            page_end=hit.page_end,
            kind=hit.kind,
            excerpt=hit.excerpt[:600],
            citation=rebt_citation(hit.itc, hit.section, hit.page_start),
            score=round(hit.score, 4),
        )
        for hit in kb.search(query, limit=limit)
    ]


async def _library(query: str, document_ids: list[str] | None, user_token: str, limit: int) -> list[Evidence]:
    hits = await library_source().search(user_token, query, document_ids=document_ids, knowledge_type=None, limit=limit)
    evidence = []
    for hit in hits:
        try:
            evidence.append(
                Evidence(
                    id="",
                    origin="library",
                    source_id=library_ref(str(hit["document_id"])),
                    title=str(hit["title"])[:160],
                    section=str(hit.get("section", ""))[:200],
                    page_start=int(hit["page_start"]),
                    page_end=int(hit["page_end"]),
                    kind=str(hit.get("kind", "text"))[:20],
                    excerpt=str(hit.get("excerpt", ""))[:600],
                    citation=str(hit["citation"])[:400],
                    score=max(float(hit.get("score", 0)), 0.0),
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return evidence


async def retrieve(
    query: str, sources: list[str], user_token: str, *, limit: int = 8, all_library: bool = False
) -> tuple[list[Evidence], list[str]]:
    """Devuelve fragmentos fusionados y avisos. `sources` limita dónde se busca."""
    warnings: list[str] = []
    ranked: list[list[Evidence]] = []
    if REBT_SOURCE in sources:
        ranked.append(_rebt(query, limit))
    ids = None if all_library else library_ids(sources)
    if all_library or ids:
        try:
            ranked.append(await _library(query, ids, user_token, limit))
        except LibraryUnavailable:
            warnings.append("La biblioteca de documentos no responde; solo se ha buscado en el REBT.")
    scores: dict[str, float] = {}
    items: dict[str, Evidence] = {}
    for results in ranked:
        for position, item in enumerate(results, start=1):
            key = f"{item.source_id}|{item.section}|{item.page_start}|{item.excerpt[:60]}"
            scores[key] = scores.get(key, 0.0) + 1.0 / (RRF_K + position)
            items.setdefault(key, item)
    ordered = sorted(scores, key=scores.get, reverse=True)[:limit]
    fused = [
        items[key].model_copy(update={"id": f"E{index}", "score": round(scores[key], 5)})
        for index, key in enumerate(ordered, start=1)
    ]
    return fused, warnings
