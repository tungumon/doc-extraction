"""Unit tests for zero-LLM DeterministicStrategy (Task 4.2)."""

from pathlib import Path

from doc_extraction.discovery import discover_schema
from doc_extraction.loaders import load_document


def test_deterministic_strategy_runs_offline_without_api_keys(monkeypatch) -> None:
    monkeypatch.delenv("LANGEXTRACT_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    raw_doc = (
        "Invoice Number: INV-2026-42\n"
        "Issue Date: 2026-04-10\n"
        "Contact: billing@acme.example\n"
        "Total Due: $1,250.00\n"
        "Discount: 10%\n"
    )
    schema = discover_schema(raw_doc, strategy="deterministic")
    field_map = {f.name: f for f in schema.fields}

    assert "invoice_number" in field_map
    assert field_map["issue_date"].type == "date"
    assert field_map["total_due"].type == "number"
    assert "email" in field_map
    assert "monetary_amount" in field_map
    assert "percentage" in field_map


def test_deterministic_strategy_respects_max_fields_and_per_doc_independence(tmp_path: Path) -> None:
    md_doc = tmp_path / "contract.md"
    md_doc.write_text(
        "# Master Services Agreement\n\n"
        "Client: Northwind Traders\n"
        "| Milestone | Fee |\n"
        "| --- | --- |\n"
        "| Kickoff | $5000 |\n",
        encoding="utf-8",
    )
    contract_schema = discover_schema(load_document(md_doc), strategy="deterministic", max_fields=3)
    assert len(contract_schema.fields) == 3

    medical_schema = discover_schema(
        "Patient Name: Jane Doe\nDiagnosis: Seasonal Allergies\n",
        strategy="deterministic",
    )
    contract_names = {f.name for f in contract_schema.fields}
    medical_names = {f.name for f in medical_schema.fields}
    assert contract_names != medical_names
    assert "patient_name" in medical_names
    assert "patient_name" not in contract_names


def test_deterministic_strategy_generates_grounded_examples_when_requested() -> None:
    raw_doc = (
        "Invoice Number: INV-2026-42\n"
        "Issue Date: 2026-04-10\n"
        "Total Due: $1,250.00\n"
    )
    schema_default = discover_schema(raw_doc, strategy="deterministic")
    assert schema_default.examples == []

    schema_with_examples = discover_schema(
        raw_doc,
        strategy="deterministic",
        generate_examples=True,
    )
    assert len(schema_with_examples.examples) == 1
    ex = schema_with_examples.examples[0]
    assert len(ex.extractions) >= 3
    for item in ex.extractions:
        assert item.text in ex.text

