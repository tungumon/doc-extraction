"""Unit tests for ExtractionSchema google/langextract adapter (Task 3.3)."""

import json

import langextract as lx

from doc_extraction.models import (
    ExtractionSchema,
    SchemaExample,
    SchemaExampleExtraction,
    SchemaField,
)


def test_to_langextract_produces_valid_config_and_output_schema() -> None:
    schema = ExtractionSchema(
        name="medical_note",
        prompt_description="Extract medications and dosages.",
        fields=[
            SchemaField(
                name="medication",
                type="string",
                description="Drug name",
                required=True,
                attributes={"route": "administration route"},
            ),
            SchemaField(
                name="frequency",
                type="string",
                enum=["daily", "bid", "prn"],
            ),
        ],
        examples=[
            SchemaExample(
                text="Take Aspirin daily.",
                extractions=[
                    SchemaExampleExtraction(
                        field="medication",
                        text="Aspirin",
                        attributes={"route": "oral"},
                    ),
                    SchemaExampleExtraction(field="frequency", text="daily"),
                ],
            )
        ],
    )

    cfg = schema.to_langextract()
    assert "Extract medications and dosages." in cfg.prompt_description
    assert "medication" in cfg.prompt_description
    assert "daily, bid, prn" in cfg.prompt_description
    assert cfg.output_schema is not None
    # Validate against langextract's own schema validator
    lx.schema.validate_output_schema(cfg.output_schema)
    assert len(cfg.examples) == 1
    assert isinstance(cfg.examples[0], lx.data.ExampleData)
    assert cfg.examples[0].extractions[0].extraction_class == "medication"


def test_programmatic_edits_propagate_to_all_adapters() -> None:
    schema = ExtractionSchema(
        name="receipt",
        fields=[SchemaField(name="merchant", type="string")],
    )
    schema.add_field(SchemaField(name="total", type="number", required=True))
    schema.remove_field("merchant")

    lx_cfg = schema.to_langextract()
    assert "total" in lx_cfg.prompt_description
    assert "merchant" not in lx_cfg.prompt_description

    json_dict = json.loads(schema.to_json())
    assert list(json_dict["properties"].keys()) == ["total"]

    csv_text = schema.to_csv()
    assert "total" in csv_text
    assert "merchant" not in csv_text
