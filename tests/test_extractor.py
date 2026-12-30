"""Unit tests for Stage 2 Extractor and extract() with mocked langextract (Task 5.1)."""

from pathlib import Path
from unittest.mock import patch

import langextract as lx

from doc_extraction.extractor import Extractor, extract
from doc_extraction.models import ExtractionSchema, SchemaField


def _mock_annotated_doc() -> lx.data.AnnotatedDocument:
    return lx.data.AnnotatedDocument(
        text="Invoice INV-55 from Acme Corp due 2026-08-01.",
        extractions=[
            lx.data.Extraction(
                extraction_class="invoice_number",
                extraction_text="INV-55",
                char_interval=lx.data.CharInterval(start_pos=8, end_pos=14),
                attributes={"verified": "yes"},
            ),
            lx.data.Extraction(
                extraction_class="vendor",
                extraction_text="Hallucinated Vendor",
                char_interval=None,
            ),
        ],
    )


def test_extract_bypass_stage1_preserves_grounding_and_passes_options() -> None:
    schema = ExtractionSchema(
        name="invoice",
        prompt_description="Extract invoice number and vendor.",
        fields=[
            SchemaField(name="invoice_number", type="string", required=True),
            SchemaField(name="vendor", type="string"),
        ],
    )

    with patch("doc_extraction.extractor.lx.extract", return_value=_mock_annotated_doc()) as mock_lx:
        result = extract(
            "Invoice INV-55 from Acme Corp due 2026-08-01.",
            schema,
            model_id="gpt-4o",
            extraction_passes=2,
            max_workers=4,
        )

    mock_lx.assert_called_once()
    kwargs = mock_lx.call_args.kwargs
    assert kwargs["model_id"] == "gpt-4o"
    assert kwargs["extraction_passes"] == 2
    assert kwargs["max_workers"] == 4
    assert kwargs["output_schema"] is not None
    assert "invoice_number" in kwargs["prompt_description"]

    assert result.schema_name == "invoice"
    assert result.raw_document is not None
    assert len(result.items) == 2
    assert result.items[0].grounded is True
    assert result.items[0].char_start == 8
    assert result.items[0].char_end == 14
    assert result.items[1].grounded is False


def test_extract_grounded_only_filters_ungrounded_items(tmp_path: Path) -> None:
    schema = ExtractionSchema(
        name="invoice",
        fields=[SchemaField(name="invoice_number", type="string")],
    )
    schema_path = tmp_path / "saved_schema.json"
    schema.to_json(path=schema_path)
    loaded_schema = ExtractionSchema.from_json(schema_path)

    extractor = Extractor(model_id="gemini-3.5-flash")
    with patch("doc_extraction.extractor.lx.extract", return_value=_mock_annotated_doc()):
        result = extractor.extract(
            "Invoice INV-55 from Acme Corp due 2026-08-01.",
            loaded_schema,
            grounded_only=True,
        )

    assert len(result.items) == 1
    assert result.items[0].field == "invoice_number"
    assert result.items[0].text == "INV-55"


def test_extract_auto_omits_output_schema_for_ollama_with_examples() -> None:
    from doc_extraction.models import SchemaExample, SchemaExampleExtraction

    schema = ExtractionSchema(
        name="invoice",
        fields=[SchemaField(name="invoice_number", type="string")],
        examples=[
            SchemaExample(
                text="Invoice INV-55 from Acme Corp.",
                extractions=[SchemaExampleExtraction(field="invoice_number", text="INV-55")],
            )
        ],
    )

    with patch("doc_extraction.extractor.lx.extract", return_value=_mock_annotated_doc()) as mock_lx:
        result = extract(
            "Invoice INV-55 from Acme Corp due 2026-08-01.",
            schema,
            model_id="gemma2:2b",
            model_url="http://localhost:11434",
        )

    kwargs = mock_lx.call_args.kwargs
    assert "output_schema" not in kwargs
    assert len(kwargs["examples"]) == 1
    assert result.schema_name == "invoice"


def test_extract_raises_clear_error_for_ollama_without_examples() -> None:
    import pytest

    schema = ExtractionSchema(
        name="invoice",
        fields=[SchemaField(name="invoice_number", type="string")],
    )

    with pytest.raises(ValueError, match="generate_examples=True"):
        extract(
            "Invoice INV-55 from Acme Corp.",
            schema,
            model_id="gemma2:2b",
        )

