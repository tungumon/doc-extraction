"""Unit tests for plain text and Markdown loaders (Task 2.1)."""

from pathlib import Path

import pytest

from doc_extraction.loaders.base import DocumentLoader
from doc_extraction.loaders.markdown import MarkdownLoader
from doc_extraction.loaders.text import TextLoader
from doc_extraction.models import EmptyDocumentError


def test_loaders_implement_protocol() -> None:
    assert isinstance(TextLoader(), DocumentLoader)
    assert isinstance(MarkdownLoader(), DocumentLoader)


def test_text_loader_raw_string_and_key_values() -> None:
    raw = "Invoice Number: INV-1001\nDate: 2026-05-01\nWebsite: https://example.com\n"
    doc = TextLoader().load_text(raw)
    assert doc.text == raw
    assert doc.metadata.format == "text"
    assert doc.metadata.key_values["Invoice Number"] == "INV-1001"
    assert doc.metadata.key_values["Date"] == "2026-05-01"
    assert "Website" in doc.metadata.key_values
    assert "https" not in doc.metadata.key_values


def test_text_loader_file_and_empty_error(tmp_path: Path) -> None:
    txt_file = tmp_path / "note.txt"
    txt_file.write_text("Author: Alice\nHello world.", encoding="utf-8")
    doc = TextLoader().load(txt_file)
    assert doc.metadata.source == str(txt_file)
    assert doc.metadata.key_values["Author"] == "Alice"

    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("   \n", encoding="utf-8")
    with pytest.raises(EmptyDocumentError):
        TextLoader().load(empty_file)


def test_markdown_loader_extracts_headings_tables_and_kv(tmp_path: Path) -> None:
    md_file = tmp_path / "report.md"
    md_file.write_text(
        "# Quarterly Summary\n\n"
        "Owner: Finance Team\n\n"
        "## Revenue Breakdown\n\n"
        "| Region | Revenue | Growth |\n"
        "| --- | --- | --- |\n"
        "| EMEA | $1.2M | 12% |\n",
        encoding="utf-8",
    )
    doc = MarkdownLoader().load(md_file)
    assert doc.metadata.format == "markdown"
    assert doc.metadata.headings == ["Quarterly Summary", "Revenue Breakdown"]
    assert doc.metadata.key_values["Owner"] == "Finance Team"
    assert doc.metadata.table_headers == [["Region", "Revenue", "Growth"]]
