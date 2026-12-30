"""Unit tests for core data models and typed exceptions."""

import pytest

from doc_extraction.models import (
    Document,
    DocumentMetadata,
    EmptyDocumentError,
    ExtractedItem,
    ExtractionResult,
    ExtractionSchema,
    LangExtractConfig,
    SchemaExample,
    SchemaExampleExtraction,
    SchemaField,
    UnsupportedDocumentFormatError,
)


def test_document_rejects_empty_or_whitespace_text() -> None:
    with pytest.raises(EmptyDocumentError):
        Document(text="")
    with pytest.raises(EmptyDocumentError):
        Document(text="   \n\t  ")


def test_document_preserves_metadata_cues() -> None:
    meta = DocumentMetadata(
        source="invoice.pdf",
        format="pdf",
        headings=["Invoice #123"],
        key_values={"Total": "$100.00"},
        table_headers=[["Item", "Qty", "Price"]],
    )
    doc = Document(text="Invoice #123\nTotal: $100.00", metadata=meta)
    assert doc.metadata.format == "pdf"
    assert doc.metadata.headings == ["Invoice #123"]
    assert doc.metadata.key_values["Total"] == "$100.00"
    assert doc.metadata.table_headers == [["Item", "Qty", "Price"]]


def test_schema_field_validation_and_editing() -> None:
    with pytest.raises(ValueError):
        SchemaField(name="   ")

    schema = ExtractionSchema(
        name="invoice",
        description="Invoice fields",
        prompt_description="Extract invoice metadata.",
        fields=[
            SchemaField(name="invoice_number", type="string", required=True),
            SchemaField(name="total_amount", type="number", description="Total due"),
        ],
    )
    assert schema.get_field("invoice_number") is not None
    assert schema.get_field("missing") is None

    schema.add_field(SchemaField(name="due_date", type="date"))
    assert [f.name for f in schema.fields] == ["invoice_number", "total_amount", "due_date"]

    assert schema.remove_field("total_amount") is True
    assert schema.remove_field("nonexistent") is False
    assert [f.name for f in schema.fields] == ["invoice_number", "due_date"]


def test_schema_examples_and_langextract_config() -> None:
    example = SchemaExample(
        text="Invoice #42 due 2026-01-15",
        extractions=[
            SchemaExampleExtraction(field="invoice_number", text="42"),
            SchemaExampleExtraction(field="due_date", text="2026-01-15"),
        ],
    )
    schema = ExtractionSchema(examples=[example])
    assert len(schema.examples) == 1
    assert schema.examples[0].extractions[0].field == "invoice_number"

    cfg = LangExtractConfig(prompt_description="Extract invoice fields.")
    assert cfg.prompt_description == "Extract invoice fields."
    assert cfg.output_schema is None
    assert cfg.examples == []


def test_extraction_result_and_exceptions() -> None:
    item = ExtractedItem(
        field="vendor",
        text="Acme Corp",
        attributes={"role": "seller"},
        char_start=0,
        char_end=9,
        grounded=True,
    )
    result = ExtractionResult(schema_name="invoice", items=[item])
    assert result.items[0].grounded is True

    err = UnsupportedDocumentFormatError(".xlsx", (".pdf", ".docx", ".html", ".md", ".txt"))
    assert ".xlsx" in str(err)
    assert ".pdf" in str(err)
