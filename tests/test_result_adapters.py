"""Unit tests for ExtractionResult JSON and CSV adapters (Task 5.2)."""

import json
from pathlib import Path

from doc_extraction.models import ExtractedItem, ExtractionResult


def _sample_result() -> ExtractionResult:
    return ExtractionResult(
        schema_name="invoice",
        items=[
            ExtractedItem(
                field="invoice_number",
                text="INV-100",
                attributes={"source": "header"},
                char_start=0,
                char_end=7,
                grounded=True,
            ),
            ExtractedItem(
                field="amount",
                text="$500.00",
                char_start=20,
                char_end=27,
                grounded=True,
            ),
        ],
    )


def test_result_to_dict_and_json_export(tmp_path: Path) -> None:
    result = _sample_result()
    as_dict = result.to_dict()
    assert as_dict["schema_name"] == "invoice"
    assert as_dict["fields"] == {"invoice_number": ["INV-100"], "amount": ["$500.00"]}
    assert len(as_dict["items"]) == 2

    out_json = tmp_path / "result.json"
    rendered = result.to_json(path=out_json)
    assert out_json.is_file()
    assert json.loads(rendered) == json.loads(out_json.read_text(encoding="utf-8"))


def test_result_to_csv_in_memory_and_disk(tmp_path: Path) -> None:
    result = _sample_result()
    out_csv = tmp_path / "result.csv"
    rendered = result.to_csv(path=out_csv)
    assert out_csv.is_file()
    assert out_csv.read_text(encoding="utf-8") == rendered

    lines = rendered.strip().splitlines()
    assert lines[0] == "field,text,attributes,char_start,char_end,grounded"
    assert len(lines) == 3
    assert "INV-100" in lines[1]
    assert "$500.00" in lines[2]
