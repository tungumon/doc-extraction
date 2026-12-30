"""Unit tests for ExtractionSchema CSV adapter and disk persistence (Task 3.2)."""

from pathlib import Path

from doc_extraction.models import ExtractionSchema, SchemaField


def test_schema_to_csv_in_memory() -> None:
    schema = ExtractionSchema(
        name="contract",
        fields=[
            SchemaField(
                name="party_name",
                type="string",
                description="Contracting organization",
                required=True,
            ),
            SchemaField(
                name="risk_level",
                type="string",
                description="Assessed risk",
                enum=["low", "medium", "high"],
            ),
        ],
    )
    csv_text = schema.to_csv()
    lines = csv_text.strip().splitlines()
    assert lines[0] == "name,type,description,required,enum"
    assert len(lines) == 3
    assert "low|medium|high" in lines[2]


def test_schema_csv_disk_export_and_round_trip(tmp_path: Path) -> None:
    schema = ExtractionSchema(
        name="contract",
        fields=[
            SchemaField(
                name="effective_date",
                type="date",
                description="Start date, inclusive",
                required=True,
            ),
            SchemaField(
                name="amount",
                type="number",
                description="Total fee",
                required=False,
            ),
            SchemaField(
                name="tier",
                type="string",
                description="Service tier",
                enum=["basic", "pro"],
            ),
        ],
    )
    csv_path = tmp_path / "contract.csv"
    schema.to_csv(path=csv_path)
    assert csv_path.is_file()

    reloaded = ExtractionSchema.from_csv(csv_path, name="contract")
    assert reloaded.name == "contract"
    assert reloaded.fields == schema.fields

    reloaded_from_str = ExtractionSchema.from_csv(schema.to_csv(), name="contract")
    assert reloaded_from_str.fields == schema.fields
