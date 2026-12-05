"""Extraccion de texto y embedding determinista de sustitucion.

El embedding por hash no es un modelo semantico. Sirve para indexar y probar
el aislamiento por tenant hasta conectar un modelo real detras del mismo puerto.
"""

from __future__ import annotations

import hashlib
import io
import math

EMBEDDING_DIM = 32


def extract_text(extension: str, content: bytes) -> list[tuple[int, str]]:
    if extension == "pdf":
        return _pdf(content)
    if extension == "docx":
        return _docx(content)
    if extension == "xlsx":
        return _xlsx(content)
    return []


def chunk_text(pages: list[tuple[int, str]], size: int = 1000) -> list[tuple[int, str]]:
    chunks: list[tuple[int, str]] = []
    for page, text in pages:
        clean = " ".join(text.split())
        if not clean:
            continue
        for offset in range(0, len(clean), size):
            chunks.append((page, clean[offset : offset + size]))
    return chunks


def embed_text(text: str, dimensions: int = EMBEDDING_DIM) -> list[float]:
    vector = [0.0] * dimensions
    for token in text.lower().split():
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = digest[0] % dimensions
        sign = 1.0 if digest[1] % 2 == 0 else -1.0
        vector[index] += sign
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def _pdf(content: bytes) -> list[tuple[int, str]]:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    pages: list[tuple[int, str]] = []
    for index, page in enumerate(reader.pages, start=1):
        pages.append((index, page.extract_text() or ""))
    return pages


def _docx(content: bytes) -> list[tuple[int, str]]:
    import docx

    document = docx.Document(io.BytesIO(content))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    return [(1, text)]


def _xlsx(content: bytes) -> list[tuple[int, str]]:
    import openpyxl

    workbook = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    lines: list[str] = []
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows(values_only=True):
            cells = [str(cell) for cell in row if cell is not None]
            if cells:
                lines.append("\t".join(cells))
    workbook.close()
    return [(1, "\n".join(lines))]
