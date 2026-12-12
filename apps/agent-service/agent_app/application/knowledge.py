"""Búsqueda normativa sobre el índice local del REBT.

El texto recuperado es un dato: se cita, nunca se ejecuta ni se trata como instrucción.
"""

from __future__ import annotations

import json
import math
import os
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

INDEX_FILE = "generated/rebt_index.json"
MAX_EXCERPT = 480
STOPWORDS = {
    "las",
    "los",
    "del",
    "para",
    "por",
    "con",
    "una",
    "uno",
    "que",
    "como",
    "sus",
    "este",
    "esta",
    "estos",
    "estas",
    "entre",
    "sobre",
    "cuando",
    "donde",
    "segun",
    "sera",
    "seran",
    "ser",
    "son",
    "mas",
    "sin",
    "cada",
    "todo",
    "toda",
    "todos",
    "todas",
    "otro",
    "otra",
    "otros",
    "otras",
    "dicha",
    "dicho",
}
OBLIGATION = re.compile(
    r"\b(deber[aá]n?|debe|deben|ha de|han de|obligatori[oa]s?|no podr[aá]n?|tendr[aá]n? que|"
    r"se instalar[aá]n?|se dispondr[aá]n?|ser[aá]n? necesari[oa]s?|precisar[aá]n?|requerir[aá]n?|"
    r"(?:ser[aá]n?|sean?) (?:menor|inferior|superior|como m[ií]nimo|como m[aá]ximo)|no ser[aá]n? (?:inferior|superior)|"
    r"se determinar[aá]n?|se realizar[aá]n?|se efectuar[aá]n?|cumplir[aá]n?|"
    r"se prohíbe|queda prohibid[oa])\b",
    re.IGNORECASE,
)
RECOMMENDATION = re.compile(r"\b(se recomienda|recomendable|aconsejable|preferentemente|podr[aá]n?)\b", re.IGNORECASE)
ITC_PATTERN = re.compile(r"ITC-BT-(\d{1,2})", re.IGNORECASE)


@dataclass(frozen=True)
class Citation:
    source_id: str
    document: str
    edition: str
    itc: str
    itc_title: str
    section: str
    page_start: int
    page_end: int
    excerpt: str
    kind: str
    score: float

    def as_dict(self) -> dict:
        return {
            "source_id": self.source_id,
            "document": self.document,
            "edition": self.edition,
            "itc": self.itc,
            "itc_title": self.itc_title,
            "section": self.section,
            "page_start": self.page_start,
            "page_end": self.page_end,
            "excerpt": self.excerpt,
            "kind": self.kind,
            "score": round(self.score, 3),
        }


def normalize(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value.lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def tokens(value: str) -> list[str]:
    return [
        token
        for token in re.findall(r"[a-z0-9]+", normalize(value))
        if (len(token) > 2 or token.isdigit()) and token not in STOPWORDS
    ]


def classify(sentence: str) -> str:
    if OBLIGATION.search(sentence):
        return "obligation"
    if RECOMMENDATION.search(sentence):
        return "recommendation"
    return "informative"


def _clean_title(title: str) -> str:
    return re.split(r"\s0\.\s", title, maxsplit=1)[0].strip()[:160]


def _best_sentence(text: str, query: set[str]) -> str:
    sentences = [item.strip() for item in re.split(r"(?<=[.;:])\s+", text) if item.strip()]
    if not sentences:
        return text[:MAX_EXCERPT]
    best = max(sentences, key=lambda item: len(query & set(tokens(item))))
    return best[:MAX_EXCERPT]


class KnowledgeBase:
    k1 = 1.4
    b = 0.75

    def __init__(self, payload: dict) -> None:
        source = payload.get("source", {})
        self.source_id = str(source.get("id", "desconocida"))
        self.document = str(source.get("official_id", source.get("title", "")))
        self.edition = str(source.get("edition", ""))
        self.status = str(source.get("status", ""))
        self.chunks: list[dict] = list(payload.get("chunks", []))
        self._terms = [Counter(tokens(f"{item.get('section', '')} {item.get('text', '')}")) for item in self.chunks]
        self._lengths = [sum(item.values()) for item in self._terms]
        self._avg = (sum(self._lengths) / len(self._lengths)) if self._lengths else 1.0
        frequency: Counter[str] = Counter()
        for item in self._terms:
            frequency.update(item.keys())
        total = len(self.chunks)
        self._idf = {term: math.log(1 + (total - count + 0.5) / (count + 0.5)) for term, count in frequency.items()}

    @property
    def available(self) -> bool:
        return bool(self.chunks)

    def search(self, query: str, *, itc: str | None = None, limit: int = 5) -> list[Citation]:
        wanted = tokens(query)
        if not wanted:
            return []
        itc_filter = itc
        if itc_filter is None:
            found = ITC_PATTERN.search(query)
            if found:
                itc_filter = f"ITC-BT-{int(found.group(1)):02d}"
        scored: list[tuple[float, int]] = []
        for index, terms in enumerate(self._terms):
            chunk = self.chunks[index]
            if itc_filter and chunk.get("itc") != itc_filter:
                continue
            score = 0.0
            length = self._lengths[index] or 1
            for term in wanted:
                hits = terms.get(term, 0)
                if not hits:
                    continue
                score += (
                    self._idf.get(term, 0.0)
                    * hits
                    * (self.k1 + 1)
                    / (hits + self.k1 * (1 - self.b + self.b * length / self._avg))
                )
            if score > 0:
                scored.append((score, index))
        scored.sort(reverse=True)
        query_terms = set(wanted)
        results = []
        for score, index in scored[: max(1, min(limit, 20))]:
            chunk = self.chunks[index]
            excerpt = _best_sentence(str(chunk.get("text", "")), query_terms)
            results.append(
                Citation(
                    source_id=self.source_id,
                    document=self.document,
                    edition=self.edition,
                    itc=str(chunk.get("itc", "")),
                    itc_title=_clean_title(str(chunk.get("itc_title", ""))),
                    section=str(chunk.get("section", ""))[:160],
                    page_start=int(chunk.get("page_start", 0)),
                    page_end=int(chunk.get("page_end", 0)),
                    excerpt=excerpt,
                    kind=classify(excerpt),
                    score=score,
                )
            )
        return results


def knowledge_root() -> Path | None:
    configured = os.getenv("KNOWLEDGE_ROOT", "").strip()
    if configured:
        return Path(configured)
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "knowledge"
        if (candidate / "README.md").is_file():
            return candidate
    return None


@lru_cache(maxsize=1)
def default_knowledge() -> KnowledgeBase:
    root = knowledge_root()
    if root is None:
        return KnowledgeBase({})
    path = root / INDEX_FILE
    if not path.is_file():
        return KnowledgeBase({})
    return KnowledgeBase(json.loads(path.read_text(encoding="utf-8")))
