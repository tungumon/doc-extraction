"""Unit tests for public library API surface and library-only packaging (Task 5.3)."""

import tomllib
from pathlib import Path

import doc_extraction


def test_public_api_exports() -> None:
    expected_symbols = [
        "Document",
        "DocumentMetadata",
        "ExtractionSchema",
        "SchemaField",
        "SchemaExample",
        "SchemaExampleExtraction",
        "LangExtractConfig",
        "ExtractedItem",
        "ExtractionResult",
        "load_document",
        "discover_schema",
        "SchemaGenerator",
        "StrategyType",
        "DeterministicStrategy",
        "LLMStrategy",
        "HybridStrategy",
        "Extractor",
        "extract",
        "UnsupportedDocumentFormatError",
        "EmptyDocumentError",
    ]
    for symbol in expected_symbols:
        assert hasattr(doc_extraction, symbol), f"Missing public symbol: {symbol}"


def test_pyproject_has_no_cli_entry_points() -> None:
    pyproject_path = Path(__file__).resolve().parents[1] / "pyproject.toml"
    data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    project = data.get("project", {})
    assert "scripts" not in project
    assert "gui-scripts" not in project
