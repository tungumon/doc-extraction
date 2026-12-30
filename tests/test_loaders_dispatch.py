"""Unit tests for the unified load_document dispatcher (Task 2.3)."""

from pathlib import Path

import pytest

from doc_extraction.loaders import SUPPORTED_EXTENSIONS, load_document
from doc_extraction.models import Document, UnsupportedDocumentFormatError


def test_load_document_passthrough_and_raw_string() -> None:
    original = Document(text="Already loaded.")
    assert load_document(original) is original

    from_str = load_document("Vendor: Beta LLC\nAmount: $450")
    assert from_str.metadata.format == "text"
    assert from_str.metadata.key_values["Vendor"] == "Beta LLC"


def test_load_document_dispatches_existing_files(tmp_path: Path) -> None:
    md_path = tmp_path / "notes.md"
    md_path.write_text("# Title\nBody text.", encoding="utf-8")

    doc_from_path = load_document(md_path)
    doc_from_str_path = load_document(str(md_path))
    assert doc_from_path.metadata.format == "markdown"
    assert doc_from_str_path.metadata.format == "markdown"
    assert doc_from_path.metadata.headings == ["Title"]


def test_load_document_missing_path_and_unsupported_extension(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_document(tmp_path / "does_not_exist.pdf")

    bad_file = tmp_path / "sheet.xlsx"
    bad_file.write_text("dummy", encoding="utf-8")
    with pytest.raises(UnsupportedDocumentFormatError) as exc_info:
        load_document(bad_file)
    assert ".xlsx" in str(exc_info.value)
    for ext in (".pdf", ".docx", ".html", ".md", ".txt"):
        assert ext in SUPPORTED_EXTENSIONS
