"""DOCX document loader (.docx) using python-docx."""

from __future__ import annotations

from pathlib import Path

from docx import Document as DocxDocument

from doc_extraction.loaders.base import extract_key_values
from doc_extraction.models import Document, DocumentMetadata, EmptyDocumentError


class DOCXLoader:
    """Loader for Microsoft Word (.docx) documents."""

    supported_extensions: tuple[str, ...] = (".docx",)

    def load(self, source: Path) -> Document:
        doc = DocxDocument(str(source))
        parts: list[str] = []
        headings: list[str] = []
        table_headers: list[list[str]] = []

        for paragraph in doc.paragraphs:
            content = paragraph.text.strip()
            if not content:
                continue
            parts.append(content)
            style_name = getattr(paragraph.style, "name", "") or ""
            if style_name.lower().startswith("heading") or style_name.lower() == "title":
                headings.append(content)

        for table in doc.tables:
            table_rows: list[str] = []
            for row_idx, row in enumerate(table.rows):
                cells = [cell.text.strip() for cell in row.cells]
                if not any(cells):
                    continue
                if row_idx == 0:
                    non_empty = [c for c in cells if c]
                    if non_empty:
                        table_headers.append(non_empty)
                table_rows.append(" | ".join(cells))
            if table_rows:
                parts.append("\n".join(table_rows))

        text = "\n\n".join(parts).strip()
        if not text:
            raise EmptyDocumentError(f"DOCX file '{source}' contains no extractable text.")

        return Document(
            text=text,
            metadata=DocumentMetadata(
                source=str(source),
                format="docx",
                headings=headings,
                key_values=extract_key_values(text),
                table_headers=table_headers,
            ),
        )
