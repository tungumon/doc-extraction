"""Unit tests for PDF, DOCX, and HTML loaders (Task 2.2)."""

from pathlib import Path

import pytest
from docx import Document as DocxDocument
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from doc_extraction.loaders.docx import DOCXLoader
from doc_extraction.loaders.html import HTMLLoader
from doc_extraction.loaders.pdf import PDFLoader
from doc_extraction.models import EmptyDocumentError


def _write_minimal_text_pdf(path: Path, text: str) -> None:
    """Create a valid single-page PDF containing extractable text."""
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)

    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    font_ref = writer._add_object(font)
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref})}
    )

    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = DecodedStreamObject()
    stream.set_data(f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1"))
    stream_ref = writer._add_object(stream)
    page[NameObject("/Contents")] = stream_ref

    with path.open("wb") as fh:
        writer.write(fh)


def test_pdf_loader_extracts_text_and_rejects_blank_pdf(tmp_path: Path) -> None:
    pdf_path = tmp_path / "sample.pdf"
    _write_minimal_text_pdf(pdf_path, "Invoice Number: INV-999")
    doc = PDFLoader().load(pdf_path)
    assert doc.metadata.format == "pdf"
    assert "INV-999" in doc.text
    assert doc.metadata.key_values.get("Invoice Number") == "INV-999"
    assert doc.metadata.extra["page_count"] == 1

    blank_pdf = tmp_path / "blank.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    with blank_pdf.open("wb") as fh:
        writer.write(fh)
    with pytest.raises(EmptyDocumentError):
        PDFLoader().load(blank_pdf)


def test_docx_loader_extracts_headings_paragraphs_and_tables(tmp_path: Path) -> None:
    docx_path = tmp_path / "contract.docx"
    word = DocxDocument()
    word.add_heading("Service Agreement", level=1)
    word.add_paragraph("Client: Acme Corp")
    table = word.add_table(rows=2, cols=2)
    table.rows[0].cells[0].text = "Deliverable"
    table.rows[0].cells[1].text = "Due Date"
    table.rows[1].cells[0].text = "Phase 1"
    table.rows[1].cells[1].text = "2026-06-01"
    word.save(str(docx_path))

    doc = DOCXLoader().load(docx_path)
    assert doc.metadata.format == "docx"
    assert "Service Agreement" in doc.metadata.headings
    assert doc.metadata.key_values["Client"] == "Acme Corp"
    assert doc.metadata.table_headers == [["Deliverable", "Due Date"]]
    assert "Phase 1" in doc.text

    empty_docx = tmp_path / "empty.docx"
    DocxDocument().save(str(empty_docx))
    with pytest.raises(EmptyDocumentError):
        DOCXLoader().load(empty_docx)


def test_html_loader_strips_scripts_and_extracts_cues(tmp_path: Path) -> None:
    html_path = tmp_path / "page.html"
    html_path.write_text(
        "<html><head><style>body{color:red;}</style></head>"
        "<body><script>var secret = 1;</script>"
        "<h1>Product Spec</h1>"
        "<p>Status: Approved</p>"
        "<table><tr><th>Metric</th><th>Target</th></tr>"
        "<tr><td>Latency</td><td>50ms</td></tr></table>"
        "</body></html>",
        encoding="utf-8",
    )
    doc = HTMLLoader().load(html_path)
    assert doc.metadata.format == "html"
    assert "secret" not in doc.text
    assert "color:red" not in doc.text
    assert doc.metadata.headings == ["Product Spec"]
    assert doc.metadata.key_values["Status"] == "Approved"
    assert doc.metadata.table_headers == [["Metric", "Target"]]

    empty_html = tmp_path / "empty.html"
    empty_html.write_text("<html><script>1+1</script></html>", encoding="utf-8")
    with pytest.raises(EmptyDocumentError):
        HTMLLoader().load(empty_html)
