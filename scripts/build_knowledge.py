"""Genera la base de conocimiento local.

Entradas (ignoradas por Git):

- `REGLAMENTOS/reglamento.pdf`: REBT e ITC, Código electrónico del BOE. Si no está, se usa la copia
  de `documentacion_pdf/`.
- `PROYECTOS/*.pdf`: proyectos tipo de referencia. Son los únicos casos: las fichas anteriores se borran.

Salida en `knowledge/generated/` (ignorado por Git):

- `rebt_index.json`: fragmentos del REBT por artículo, ITC y apartado, con página impresa.
- `cases/<id>.json`: fichas anonimizadas. Solo guardan datos técnicos y los apartados que se repiten
  en al menos dos proyectos, para no arrastrar nombres, direcciones ni firmas.

El REBT de entrada es la edición consolidada del BOE (CC BY-NC-ND 4.0). El índice copia el texto
sin modificarlo y conserva la referencia; no se redistribuye en el repositorio.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REBT_CANDIDATES = (
    ROOT / "REGLAMENTOS" / "reglamento.pdf",
    ROOT / "documentacion_pdf" / "326_Reglamento_electrotecnico_para_baja_tension_e_ITC.pdf",
)
CASES_DIR = ROOT / "PROYECTOS"
OUT_DIR = ROOT / "knowledge" / "generated"
MAX_CHUNK = 2200
FIRST_BODY_PAGE = 10

ITC_HEADING = re.compile(r"^ITC-BT-(\d{2})\s*$")
ARTICLE_HEADING = re.compile(r"^Artículo (\d{1,2})\.\s*(.{0,120})$")
SECTION_HEADING = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){0,3})\.?\s+([A-ZÁÉÍÓÚÑ][^\n]{2,110})$")
PRINTED_PAGE = re.compile(r"^[–-]\s*(\d{1,4})\s*[–-]$")
NOISE = re.compile(
    r"^(REGLAMENTO ELECTROTÉCNICO PARA BAJA TENSIÓN E ITC|CÓDIGO .*|§ \d+\s.*|BOLETÍN OFICIAL DEL ESTADO"
    r"|PLC MADRID)$"
)

USE_PATTERNS = (
    ("restauracion", "Local de restauración", r"destinad[oa] a (bar|restaurante|cafeter[ií]a)|restaurante"),
    ("comercio_sanitario", "Local comercial sanitario", r"centro auditivo|cl[ií]nica|consulta"),
    ("comercio", "Local comercial", r"[oó]ptica|local comercial|tienda"),
)
CRITERIA = {
    "caida_total_4pct_alumbrado_6pct_fuerza": r"inferior a 4 ?% para l[ií]neas de alumbrado y 6 ?%",
    "compensacion_caida_di_interior": r"podr[aá] compensarse",
    "alumbrado_3pct_fuerza_5pct": r"alumbrado menor al 3 ?% y al 5 ?% para fuerza",
    "sobrecarga_iuso_in_iz": r"Iuso\s*<=\s*In\s*<=\s*Iz",
    "sobrecarga_i2_145_iz": r"1[.,]45\s*x?\s*Iz",
    "cortocircuito_icu_icc": r"Icu\s*>=\s*Icc",
    "cortocircuito_icc_min": r"Icc m[ií]n",
    "diferencial_30ma": r"30 ?mA",
    "emergencia_una_hora": r"m[ií]nimo de una hora",
    "aforo_cte_db_si": r"CTE.{0,40}Seguridad (ante|en caso de) Incendios|DB-SI",
    "eficiencia_energetica_veei": r"VALOR DE EFICIENCIA ENERG[EÉ]TICA",
    "estudio_luminico": r"c[aá]lculos? lum[ií]nicos?|estudio lum[ií]nico",
}
DOCUMENTS = {
    "memoria": r"\bMEMORIA\b",
    "calculos_justificativos": r"C[AÁ]LCULOS JUSTIFICATIVOS",
    "estudio_seguridad_salud": r"ESTUDIO (B[AÁ]SICO )?DE SEGURIDAD Y SALUD",
    "pliego_condiciones": r"PLIEGO DE CONDICIONES",
    "presupuesto": r"RESUMEN DE PRESUPUESTO|ANEJO [IVX]+: PRESUPUESTO",
    "planos": r"\bPLANOS\b",
    "esquema_unifilar": r"UNIFILAR",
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
                    "section": section or ("Inicio de la ITC" if itc != "REBT" else ""),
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


def _normalize(title: str) -> str:
    text = re.sub(r"^[\d.\s]+", "", title)
    text = unicodedata.normalize("NFKC", " ".join(text.split())).strip(" .:-_")
    return text.upper()


def _typology(head: str) -> tuple[str, str]:
    for key, label, pattern in USE_PATTERNS:
        if re.search(pattern, head, re.I):
            return key, label
    return "sin_clasificar", "Proyecto de baja tensión"


def _toc_titles(doc) -> list[str]:  # type: ignore[no-untyped-def]
    titles: list[str] = []
    for page in doc.pages(0, min(8, doc.page_count)):
        for line in page.get_text().splitlines():
            match = re.match(r"^\s*[\d.]*\s*([A-ZÁÉÍÓÚÑ][^_]{2,89}?)\s*_{4,}", line)
            key = _normalize(match.group(1)) if match else ""
            if key and key not in titles:
                titles.append(key)
    if titles:
        return titles
    for level, title, _page in doc.get_toc():
        key = _normalize(title)
        if level > 1 and 3 <= len(key) <= 90 and key not in titles:
            titles.append(key)
    return titles


def _page_of(pages: list[str], pattern: str) -> int | None:
    for number, text in enumerate(pages, start=1):
        if re.search(pattern, " ".join(text.split()), re.I):
            return number
    return None


def build_case(path: Path) -> dict:
    doc = _open(path)
    pages = [doc[index].get_text() for index in range(doc.page_count)]
    full = "\n".join(pages)
    typology, label = _typology(" ".join(pages[:3]))
    itc_counts = Counter(
        f"ITC-BT-{int(match):02d}"
        for match in re.findall(r"ITC[\s\-–]*BT[\s\-–]*(\d{1,2})", full)
        if 1 <= int(match) <= 52
    )
    caneco = re.search(r"Caneco BT\s*([\d.]+)", full)
    earthing = re.search(r"Reg\.de N\s*(TT|TN-S|TN-C-S|TN-C|IT)\b", full)
    occupancy = _first_match(r"TOTAL OCUPACI[OÓ]N\s*(\d{1,4})\s*PERSONAS", full)
    image_only = sum(1 for page in doc if len(page.get_text().strip()) <= 80 and page.get_images())
    return {
        "case_id": _sha256(path)[:12],
        "typology": typology,
        "label": label,
        "quality": "Proyecto profesional de referencia; no revisado por Ixentia",
        "anonymized": True,
        "pages": doc.page_count,
        "image_only_pages": image_only,
        "documents": {key: bool(re.search(pattern, full)) for key, pattern in DOCUMENTS.items()},
        "calculation_tool": {
            "name": "Caneco BT" if caneco else None,
            "version": caneco.group(1) if caneco else None,
            "report_pages": sum(1 for page in pages if "Caneco BT" in page),
        },
        "supply": {
            "earthing_system": earthing.group(1) if earthing else None,
            "three_phase_400v": bool(re.search(r"\b400 ?V\b", full)),
        },
        "occupancy_persons": int(occupancy) if occupancy else None,
        "itc_references": dict(itc_counts.most_common()),
        "criteria": {
            key: {"present": page is not None, "page": page}
            for key, pattern in CRITERIA.items()
            for page in [_page_of(pages, pattern)]
        },
        "toc_titles": _toc_titles(doc),
        "sha256": _sha256(path),
        "usage_note": "Ejemplo orientativo. No es norma ni prueba que una solución valga para otro proyecto.",
    }


def main() -> None:
    rebt_path = next((path for path in REBT_CANDIDATES if path.is_file()), None)
    if rebt_path is None:
        raise SystemExit("falta REGLAMENTOS/reglamento.pdf")
    if not CASES_DIR.is_dir():
        raise SystemExit("falta PROYECTOS/")
    cases_dir = OUT_DIR / "cases"
    cases_dir.mkdir(parents=True, exist_ok=True)
    index = build_rebt(rebt_path)
    (OUT_DIR / "rebt_index.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    itcs = sorted({chunk["itc"] for chunk in index["chunks"]})
    print(f"REBT ({rebt_path.parent.name}): {len(index['chunks'])} fragmentos, {len(itcs)} bloques")
    for stale in cases_dir.glob("*.json"):
        stale.unlink()
    cases = [build_case(path) for path in sorted(CASES_DIR.glob("*.pdf"))]
    titles = [case.pop("toc_titles") for case in cases]
    shared = Counter(title for own in titles for title in set(own))
    common = [title for title, count in shared.most_common() if count >= 2]
    for case, own in zip(cases, titles, strict=True):
        case["structure"] = [title for title in own if shared[title] >= 2]
        (cases_dir / f"{case['case_id']}.json").write_text(
            json.dumps(case, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"Caso {case['case_id']}: {case['label']} ({case['pages']} páginas)")
    print(f"Apartados comunes a dos o más proyectos: {len(common)}")


if __name__ == "__main__":
    sys.exit(main())
