import io
from pathlib import Path

import pytest
from ixentia_parsers import chunk_text, embed_text, inspect_upload, parse_bc3
from ixentia_parsers.files import EICAR, FileRejected
from openpyxl import Workbook
from pypdf import PdfWriter


def test_rejects_eicar_and_unknown_type() -> None:
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    buffer = io.BytesIO()
    writer.write(buffer)
    pdf = buffer.getvalue()
    assert inspect_upload("plano.pdf", pdf) == "pdf"
    with pytest.raises(FileRejected):
        inspect_upload("plano.pdf", pdf + EICAR)
    with pytest.raises(FileRejected):
        inspect_upload("notas.txt", b"hola")


def test_office_containers() -> None:
    import docx

    document = docx.Document()
    document.add_paragraph("Memoria ficticia de alumbrado")
    docx_buffer = io.BytesIO()
    document.save(docx_buffer)
    assert inspect_upload("memoria.docx", docx_buffer.getvalue()) == "docx"

    workbook = Workbook()
    workbook.active["A1"] = "Circuito"
    xlsx_buffer = io.BytesIO()
    workbook.save(xlsx_buffer)
    assert inspect_upload("mediciones.xlsx", xlsx_buffer.getvalue()) == "xlsx"
    with pytest.raises(FileRejected):
        inspect_upload("mediciones.xlsx", docx_buffer.getvalue())


def test_bc3_total_and_embedding() -> None:
    content = (
        Path(__file__).resolve().parents[1]
        / "apps/mock-vendor-service/fixtures/menfis_go/exports/presupuesto_demo.bc3"
    ).read_text(encoding="utf-8")
    parsed = parse_bc3(content)
    assert parsed.full_validation is False
    assert parsed.total == 125.0
    chunks = chunk_text([(1, "alumbrado cuadro general " * 80)])
    assert chunks
    first = embed_text("alumbrado cuadro")
    assert embed_text("alumbrado cuadro") == first
    assert len(first) == 32
