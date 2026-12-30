"""Plain text loader (raw strings and .txt files)."""

from __future__ import annotations

from pathlib import Path

from doc_extraction.loaders.base import extract_key_values
from doc_extraction.models import Document, DocumentMetadata, EmptyDocumentError


class TextLoader:
    """Loader for plain text files and raw strings."""

    supported_extensions: tuple[str, ...] = (".txt",)

    def load(self, source: Path) -> Document:
        text = source.read_text(encoding="utf-8")
        if not text.strip():
            raise EmptyDocumentError(f"Plain text file '{source}' is empty.")
        return Document(
            text=text,
            metadata=DocumentMetadata(
                source=str(source),
                format="text",
                key_values=extract_key_values(text),
            ),
        )

    def load_text(self, text: str, *, source: str | None = None) -> Document:
        """Wrap a raw string into a normalized Document."""
        if not text or not text.strip():
            raise EmptyDocumentError("Input text must not be empty.")
        return Document(
            text=text,
            metadata=DocumentMetadata(
                source=source,
                format="text",
                key_values=extract_key_values(text),
            ),
        )
