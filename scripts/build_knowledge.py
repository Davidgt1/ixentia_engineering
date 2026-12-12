"""Genera la base de conocimiento local a partir de los PDF de `documentacion_pdf/`.

Salida en `knowledge/generated/` (ignorado por Git):

- `rebt_index.json`: fragmentos del REBT por artículo, ITC y apartado, con página impresa.
- `cases/<id>.json`: fichas anonimizadas de proyectos tipo, sin nombres ni direcciones.

El REBT de entrada es la edición consolidada del BOE (CC BY-NC-ND 4.0). El índice copia el texto
sin modificarlo y conserva la referencia; no se redistribuye en el repositorio.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "documentacion_pdf"
OUT_DIR = ROOT / "knowledge" / "generated"
REBT_FILE = "326_Reglamento_electrotecnico_para_baja_tension_e_ITC.pdf"
MAX_CHUNK = 2200
FIRST_BODY_PAGE = 10

ITC_HEADING = re.compile(r"^ITC-BT-(\d{2})\s*$")
ARTICLE_HEADING = re.compile(r"^Artículo (\d{1,2})\.\s*(.{0,120})$")
SECTION_HEADING = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){0,3})\.?\s+([A-ZÁÉÍÓÚÑ][^\n]{2,110})$")
PRINTED_PAGE = re.compile(r"^[–-]\s*(\d{1,4})\s*[–-]$")
NOISE = re.compile(
    r"^(REGLAMENTO ELECTROTÉCNICO PARA BAJA TENSIÓN E ITC|CÓDIGO .*|§ \d+\s.*|BOLETÍN OFICIAL DEL ESTADO)$"
)

CASE_HINTS = {
    "proyecto baja tension.pdf": ("residencial", "Edificio de 24 viviendas", "TFM académico"),
    "proyecto baja tension 2.pdf": (
        "publica_concurrencia",
        "Ampliación de local de pública concurrencia",
        "TFM académico",
    ),
    "PROYECTO-BAJA-TENSION-AUDITORIO.pdf": (
        "publica_concurrencia",
        "Edificio sociocultural con auditorio",
        "Proyecto profesional firmado",
    ),
}


def _open(path: Path):  # type: ignore[no-untyped-def]
    try:
        import pymupdf  # type: ignore[import-not-found]
    except ImportError:  # pragma: no cover
        import fitz as pymupdf  # type: ignore[no-redef]
    return pymupdf.open(path)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def build_rebt(path: Path) -> dict:
    doc = _open(path)
    chunks: list[dict] = []
    itc = "REBT"
    title = "Reglamento electrotécnico para baja tensión"
    section = ""
    buffer: list[str] = []
    page_start: int | None = None
    page_end: int | None = None
    expect_title = False

    def flush() -> None:
        nonlocal buffer, page_start
        text = " ".join(" ".join(buffer).split())
        if len(text) >= 60:
            chunks.append(
                {
                    "id": f"rebt-{len(chunks) + 1:05d}",
                    "itc": itc,
                    "itc_title": title,
                    "section": section,
                    "page_start": page_start,
                    "page_end": page_end,
                    "text": text,
                }
            )
        buffer = []
        page_start = None

    for index in range(FIRST_BODY_PAGE, doc.page_count):
        lines = [line.strip() for line in doc[index].get_text().splitlines()]
        printed = None
        for line in lines:
            match = PRINTED_PAGE.match(line)
            if match:
                printed = int(match.group(1))
        page = printed or index + 1
        for line in lines:
            if not line or PRINTED_PAGE.match(line) or NOISE.match(line):
                continue
            heading = ITC_HEADING.match(line)
            if heading:
                flush()
                itc = f"ITC-BT-{heading.group(1)}"
                title = ""
                section = ""
                expect_title = True
                continue
            if expect_title:
                if line.isupper() or not title:
                    title = f"{title} {line}".strip()
                    if len(title) < 160 and line.isupper():
                        continue
                expect_title = False
            article = ARTICLE_HEADING.match(line)
            sub = SECTION_HEADING.match(line)
            if article and itc == "REBT":
                flush()
                section = f"Artículo {article.group(1)}. {article.group(2)}".strip()
            elif sub and itc != "REBT" and not line.endswith((",", ";")):
                flush()
                section = f"{sub.group(1)} {sub.group(2)}".strip()
            if page_start is None:
                page_start = page
            page_end = page
            buffer.append(line)
            if sum(len(item) for item in buffer) > MAX_CHUNK:
                flush()
    flush()
    return {
        "source": {
            "id": "rebt-boe-codigo-326",
            "issuer": "Agencia Estatal Boletín Oficial del Estado",
            "title": "Reglamento electrotécnico para baja tensión e ITC (Código electrónico)",
            "document_type": "legislacion",
            "official_id": "Real Decreto 842/2002, de 2 de agosto (BOE-A-2002-18099)",
            "edition": "Edición actualizada a 3 de septiembre de 2025",
            "territory": "España",
            "status": "vigente_pendiente_de_verificar",
            "license": "CC BY-NC-ND 4.0. Uso interno; no se redistribuye",
            "file": path.name,
            "sha256": _sha256(path),
        },
        "chunks": chunks,
    }


def _first_match(pattern: str, text: str) -> str | None:
    match = re.search(pattern, text, re.I)
    return match.group(1).replace(",", ".") if match else None


def build_case(path: Path) -> dict:
    doc = _open(path)
    pages = [doc[index].get_text() for index in range(doc.page_count)]
    full = "\n".join(pages)
    typology, label, quality = CASE_HINTS.get(path.name, ("sin_clasificar", "Proyecto BT", "Sin revisar"))
    itc_counts: dict[str, int] = {}
    for match in re.finditer(r"ITC[- ]?BT[- ]?(\d{2})", full):
        key = f"ITC-BT-{match.group(1)}"
        itc_counts[key] = itc_counts.get(key, 0) + 1
    headings: list[str] = []
    for line in full.splitlines():
        text = line.strip()
        match = re.match(r"^(\d{1,2}(?:\.\d{1,2})?)\.?\s+([A-ZÁÉÍÓÚÑ][A-Za-zÁÉÍÓÚÑáéíóúñ ,()/-]{3,80})$", text)
        if match and text not in headings and len(headings) < 60 and not re.search(r"\d{3,}", text):
            headings.append(text)
    voltage_drop: list[dict] = []
    for index, page in enumerate(pages, start=1):
        for sentence in re.findall(r"[^.\n]{0,160}ca[ií]da de tensi[oó]n[^.\n]{0,160}", page, re.I):
            if re.search(r"\d", sentence) and len(voltage_drop) < 12:
                voltage_drop.append({"page": index, "text": " ".join(sentence.split())})
    return {
        "case_id": hashlib.sha256(path.name.encode()).hexdigest()[:12],
        "typology": typology,
        "label": label,
        "quality": quality,
        "anonymized": True,
        "pages": doc.page_count,
        "year": _first_match(r"\b(20[0-2]\d)\b", pages[0] if pages else ""),
        "installed_power_kw": _first_match(
            r"potencia (?:total |prevista |instalada )[^\n]{0,60}?(\d+[.,]?\d*)\s*kW", full
        ),
        "itc_references": dict(sorted(itc_counts.items(), key=lambda item: -item[1])[:15]),
        "structure": headings,
        "voltage_drop_notes": voltage_drop,
        "sha256": _sha256(path),
        "usage_note": "Ejemplo orientativo. No es norma ni prueba que una solución valga para otro proyecto.",
    }


def main() -> None:
    if not SOURCE_DIR.is_dir():
        raise SystemExit("falta documentacion_pdf/")
    (OUT_DIR / "cases").mkdir(parents=True, exist_ok=True)
    rebt_path = SOURCE_DIR / REBT_FILE
    if rebt_path.is_file():
        index = build_rebt(rebt_path)
        (OUT_DIR / "rebt_index.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
        itcs = sorted({chunk["itc"] for chunk in index["chunks"]})
        print(f"REBT: {len(index['chunks'])} fragmentos, {len(itcs)} bloques")
    for path in sorted(SOURCE_DIR.glob("*.pdf")):
        if path.name == REBT_FILE:
            continue
        case = build_case(path)
        (OUT_DIR / "cases" / f"{case['case_id']}.json").write_text(
            json.dumps(case, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"Caso {case['case_id']}: {case['label']} ({case['pages']} páginas)")


if __name__ == "__main__":
    sys.exit(main())
