"""PDF document loader (.pdf) using pypdf."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader

from doc_extraction.loaders.base import extract_key_values
from doc_extraction.models import Document, DocumentMetadata, EmptyDocumentError


class PDFLoader:
    """Loader for text-based PDF documents."""

    supported_extensions: tuple[str, ...] = (".pdf",)

    def load(self, source: Path) -> Document:
        reader = PdfReader(str(source))
        page_texts: list[str] = []
        for page in reader.pages:
            extracted = (page.extract_text() or "").strip()
            if extracted:
                page_texts.append(extracted)
        text = "\n\n".join(page_texts).strip()
        if not text:
            raise EmptyDocumentError(
                f"PDF file '{source}' contains no extractable text "
                "(scanned/image-only PDFs require OCR preprocessing)."
            )
        return Document(
            text=text,
            metadata=DocumentMetadata(
                source=str(source),
                format="pdf",
                key_values=extract_key_values(text),
                extra={"page_count": len(reader.pages)},
            ),
        )
