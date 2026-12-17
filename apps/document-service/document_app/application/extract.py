"""Validación y extracción de documentos de la biblioteca: PDF, Markdown, TXT y JSON.

Sin OCR: una página de PDF que solo tiene imagen se marca y el documento queda parcial.
El contenido extraído es un dato; nunca se interpreta como instrucción.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field

MAX_BYTES = 25 * 1024 * 1024
MAX_PAGES = 1500
MAX_CHARACTERS = 6_000_000
MAX_CHUNKS = 20_000
MAX_JSON_DEPTH = 20
CHUNK_CHARS = 1200
TABLE_CHARS = 4000
EICAR = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
NAME = re.compile(r"^[^\\/:*?\"<>|\x00-\x1f]{1,200}\.(pdf|md|txt|json)$", re.IGNORECASE)
NUMBERED = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){0,4})\.?\s+(\S.{1,110})$")
ITC = re.compile(r"^(ITC-BT-\d{2})\b")
MD_HEADING = re.compile(r"^(#{1,6})\s+(.{1,160}?)\s*#*$")


class Rejected(ValueError):
    """El fichero no se acepta. El motivo no se devuelve al cliente."""


@dataclass
class Block:
    page: int
    kind: str  # text, table, heading
    text: str


@dataclass
class Extraction:
    pages: int = 0
    blocks: list[Block] = field(default_factory=list)
    image_only_pages: list[int] = field(default_factory=list)
    tables: int = 0
    warnings: list[str] = field(default_factory=list)


@dataclass
class Chunk:
    ordinal: int
    kind: str
    section: str
    page_start: int
    page_end: int
    text: str


def inspect_library_upload(filename: str, content: bytes) -> str:
    name = filename.strip()
    if not NAME.match(name) or ".." in name:
        raise Rejected("nombre")
    if not content or len(content) > MAX_BYTES or EICAR in content:
        raise Rejected("contenido")
    extension = name.rsplit(".", 1)[-1].lower()
    if extension == "pdf":
        if not content.startswith(b"%PDF-"):
            raise Rejected("firma")
        return extension
    if content.startswith(b"%PDF") or b"\x00" in content:
        raise Rejected("firma")
    text = _decode(content)
    if extension == "json":
        _parse_json(text)
    return extension


def _decode(content: bytes) -> str:
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise Rejected("codificacion") from exc


def _parse_json(text: str) -> object:
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, RecursionError) as exc:
        raise Rejected("json") from exc
    if _depth(data) > MAX_JSON_DEPTH:
        raise Rejected("json")
    return data


def _depth(value: object, level: int = 0) -> int:
    if level > MAX_JSON_DEPTH:
        return level
    if isinstance(value, dict):
        return max((_depth(item, level + 1) for item in value.values()), default=level + 1)
    if isinstance(value, list):
        return max((_depth(item, level + 1) for item in value), default=level + 1)
    return level


def extract(extension: str, content: bytes) -> Extraction:
    if extension == "pdf":
        return _pdf(content)
    text = _decode(content)
    if extension == "md":
        return _markdown(text)
    if extension == "json":
        return _json(_parse_json(text))
    return _plain(text)


def _heading(line: str) -> bool:
    if len(line) > 120 or len(line) < 3:
        return False
    if ITC.match(line):
        return True
    match = NUMBERED.match(line)
    if match and not match.group(2).rstrip().endswith((",", ";")) and len(match.group(2).split()) <= 14:
        return match.group(2)[0].isupper()
    letters = [char for char in line if char.isalpha()]
    return len(letters) >= 6 and all(char.isupper() for char in letters) and len(line.split()) <= 12


def _paragraphs(page: int, text: str) -> list[Block]:
    blocks: list[Block] = []
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            blocks.append(Block(page, "text", " ".join(buffer)))
            buffer.clear()

    for raw in text.splitlines():
        line = " ".join(raw.split())
        if not line:
            flush()
        elif _heading(line):
            flush()
            blocks.append(Block(page, "heading", line))
        else:
            buffer.append(line)
    flush()
    return blocks


def _pdf(content: bytes) -> Extraction:
    import pymupdf

    result = Extraction()
    try:
        document = pymupdf.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise Rejected("pdf") from exc
    with document:
        if document.needs_pass:
            raise Rejected("cifrado")
        if document.page_count > MAX_PAGES:
            raise Rejected("paginas")
        result.pages = document.page_count
        for page in document:
            number = page.number + 1
            boxes = []
            try:
                tables = page.find_tables().tables
            except Exception:
                tables = []
                result.warnings.append(f"Página {number}: no se pudieron leer las tablas.")
            for table in tables:
                markdown = (table.to_markdown() or "").strip()
                if markdown:
                    boxes.append(pymupdf.Rect(table.bbox))
                    result.blocks.append(Block(number, "table", markdown[:TABLE_CHARS]))
                    result.tables += 1
            lines = []
            for block in page.get_text("blocks", sort=True):
                rect = pymupdf.Rect(block[:4])
                if block[6] == 0 and not any(rect.intersects(box) for box in boxes):
                    lines.append(block[4])
            text = "\n\n".join(lines)
            if not text.strip() and not tables:
                if page.get_images(full=False):
                    result.image_only_pages.append(number)
                continue
            result.blocks.extend(_paragraphs(number, text))
    if result.image_only_pages:
        result.warnings.append(
            f"{len(result.image_only_pages)} páginas solo tienen imagen y no se han leído (sin OCR)."
        )
    return result


def _markdown(text: str) -> Extraction:
    result = Extraction(pages=1)
    buffer: list[str] = []
    in_table = False

    def flush() -> None:
        nonlocal in_table
        joined = "\n".join(buffer).strip()
        if joined:
            if in_table:
                result.blocks.append(Block(1, "table", joined[:TABLE_CHARS]))
                result.tables += 1
            else:
                result.blocks.append(Block(1, "text", " ".join(joined.split())))
        buffer.clear()
        in_table = False

    for raw in text.splitlines():
        line = raw.rstrip()
        heading = MD_HEADING.match(line.strip())
        if heading:
            flush()
            result.blocks.append(Block(1, "heading", heading.group(2).strip()))
            continue
        is_table = line.strip().startswith("|")
        if not line.strip() or is_table != in_table:
            flush()
            in_table = is_table
        if line.strip():
            buffer.append(line)
    flush()
    return result


def _plain(text: str) -> Extraction:
    result = Extraction(pages=1)
    pages = text.split("\f")
    result.pages = len(pages)
    for number, page_text in enumerate(pages, start=1):
        result.blocks.extend(_paragraphs(number, page_text))
    return result


def _json(data: object) -> Extraction:
    result = Extraction(pages=1)
    items = data.items() if isinstance(data, dict) else [("datos", data)]
    for key, value in items:
        result.blocks.append(Block(1, "heading", str(key)[:120]))
        lines = list(_flatten(value, str(key)))
        for start in range(0, len(lines), 40):
            result.blocks.append(Block(1, "text", "\n".join(lines[start : start + 40])))
    return result


def _flatten(value: object, path: str):
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _flatten(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _flatten(item, f"{path}[{index}]")
    else:
        yield f"{path}: {value}"


def chunk(extraction: Extraction) -> list[Chunk]:
    chunks: list[Chunk] = []
    section = ""
    parts: list[str] = []
    first_page = last_page = 0
    characters = 0

    def emit(kind: str, text: str, start: int, end: int) -> None:
        nonlocal characters
        if len(chunks) >= MAX_CHUNKS or characters >= MAX_CHARACTERS:
            return
        characters += len(text)
        chunks.append(Chunk(len(chunks) + 1, kind, section[:200], start, end, text))

    def flush() -> None:
        nonlocal first_page
        if parts:
            emit("text", "\n\n".join(parts), first_page, last_page)
            parts.clear()
        first_page = 0

    for block in extraction.blocks:
        if block.kind == "heading":
            flush()
            section = block.text
            continue
        if block.kind == "table":
            flush()
            emit("table", block.text, block.page, block.page)
            continue
        text = block.text
        while len(text) > CHUNK_CHARS:
            cut = text.rfind(". ", 0, CHUNK_CHARS)
            cut = cut + 1 if cut > CHUNK_CHARS // 2 else CHUNK_CHARS
            flush()
            emit("text", text[:cut].strip(), block.page, block.page)
            text = text[cut:].strip()
        if parts and sum(len(item) for item in parts) + len(text) > CHUNK_CHARS:
            flush()
        if not parts:
            first_page = block.page
        parts.append(text)
        last_page = block.page
    flush()
    if len(chunks) >= MAX_CHUNKS or characters >= MAX_CHARACTERS:
        extraction.warnings.append("El documento supera el límite de fragmentos; se ha indexado solo el principio.")
    return chunks


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def terms(text: str) -> list[str]:
    return [token for token in re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:\.[0-9]+)*", normalize(text)) if len(token) > 2]


def excerpt(text: str, query: str, width: int = 320) -> str:
    plain = " ".join(text.split())
    lowered = normalize(plain)
    positions = [lowered.find(term) for term in terms(query) if lowered.find(term) >= 0]
    start = max(0, min(positions) - width // 3) if positions else 0
    snippet = plain[start : start + width]
    return ("…" if start else "") + snippet + ("…" if start + width < len(plain) else "")
