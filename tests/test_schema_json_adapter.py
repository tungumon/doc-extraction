"""Unit tests for ExtractionSchema JSON adapter and disk persistence (Task 3.1)."""

import json
from pathlib import Path

from doc_extraction.models import (
    ExtractionSchema,
    SchemaExample,
    SchemaExampleExtraction,
    SchemaField,
)


def _sample_schema() -> ExtractionSchema:
    return ExtractionSchema(
        name="invoice_schema",
        description="Schema for commercial invoices",
        prompt_description="Extract invoice identifiers and totals verbatim.",
        fields=[
            SchemaField(
                name="invoice_number",
                type="string",
                description="Unique invoice ID",
                required=True,
            ),
            SchemaField(
                name="issue_date",
                type="date",
                description="Invoice issue date",
            ),
            SchemaField(
                name="status",
                type="string",
                enum=["paid", "unpaid", "overdue"],
                attributes={"currency": "ISO currency code"},
            ),
        ],
        examples=[
            SchemaExample(
                text="Invoice INV-7 issued 2026-03-01 is paid.",
                extractions=[
                    SchemaExampleExtraction(field="invoice_number", text="INV-7"),
                    SchemaExampleExtraction(field="status", text="paid"),
                ],
            )
        ],
    )


def test_schema_to_json_in_memory() -> None:
    schema = _sample_schema()
    rendered = schema.to_json()
    parsed = json.loads(rendered)
    assert parsed["title"] == "invoice_schema"
    assert parsed["properties"]["issue_date"]["format"] == "date"
    assert parsed["properties"]["status"]["enum"] == ["paid", "unpaid", "overdue"]
    assert parsed["required"] == ["invoice_number"]


def test_schema_json_disk_export_and_lossless_round_trip(tmp_path: Path) -> None:
    schema = _sample_schema()
    out_file = tmp_path / "nested" / "invoice.schema.json"
    schema.to_json(path=out_file)
    assert out_file.is_file()

    reloaded_from_path = ExtractionSchema.from_json(out_file)
    reloaded_from_str_path = ExtractionSchema.from_json(str(out_file))
    reloaded_from_json_str = ExtractionSchema.from_json(out_file.read_text(encoding="utf-8"))

    for reloaded in (reloaded_from_path, reloaded_from_str_path, reloaded_from_json_str):
        assert reloaded == schema
