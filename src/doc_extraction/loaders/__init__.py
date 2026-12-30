"""Unified multi-format document loader dispatcher."""

from __future__ import annotations

from pathlib import Path

from doc_extraction.loaders.base import DocumentLoader
from doc_extraction.loaders.docx import DOCXLoader
from doc_extraction.loaders.html import HTMLLoader
from doc_extraction.loaders.markdown import MarkdownLoader
from doc_extraction.loaders.pdf import PDFLoader
from doc_extraction.loaders.text import TextLoader
from doc_extraction.models import Document, UnsupportedDocumentFormatError

_LOADERS: tuple[DocumentLoader, ...] = (
    PDFLoader(),
    DOCXLoader(),
    HTMLLoader(),
    MarkdownLoader(),
    TextLoader(),
)

_EXTENSION_MAP: dict[str, DocumentLoader] = {
    ext: loader
    for loader in _LOADERS
    for ext in loader.supported_extensions
}

SUPPORTED_EXTENSIONS: tuple[str, ...] = tuple(sorted(_EXTENSION_MAP.keys()))


def load_document(source: str | Path | Document) -> Document:
    """Load a Document from a Document instance, local file path, or raw string.

    - `Document` instances are returned as-is.
    - `Path` objects are always loaded from disk (raising `FileNotFoundError` or
      `UnsupportedDocumentFormatError` when invalid).
    - `str` values that point to an existing local file are loaded from disk;
      otherwise they are treated as raw plain text.
    """
    if isinstance(source, Document):
        return source

    if isinstance(source, Path):
        return _load_path(source)

    if isinstance(source, str):
        if "\n" not in source and source.strip():
            candidate = Path(source)
            if candidate.is_file():
                return _load_path(candidate)
        return TextLoader().load_text(source)

    raise TypeError(
        f"Unsupported source type {type(source).__name__!r}; "
        "expected str, pathlib.Path, or Document."
    )


def _load_path(path: Path) -> Document:
    if not path.exists():
        raise FileNotFoundError(f"Document file not found: '{path}'")
    ext = path.suffix.lower()
    loader = _EXTENSION_MAP.get(ext)
    if loader is None:
        raise UnsupportedDocumentFormatError(ext or "<none>", SUPPORTED_EXTENSIONS)
    return loader.load(path)


__all__ = [
    "DOCXLoader",
    "DocumentLoader",
    "HTMLLoader",
    "MarkdownLoader",
    "PDFLoader",
    "SUPPORTED_EXTENSIONS",
    "TextLoader",
    "load_document",
]
