"""End-to-end integration tests spanning ingestion, Stage 1, adapters, and Stage 2 (Task 6.1)."""

import json
from pathlib import Path
from unittest.mock import patch

import langextract as lx
from docx import Document as DocxDocument

from doc_extraction import (
    ExtractionSchema,
    SchemaField,
    discover_schema,
    extract,
    load_document,
)


def _make_fake_annotated(text: str) -> lx.data.AnnotatedDocument:
    return lx.data.AnnotatedDocument(
        text=text,
        extractions=[
            lx.data.Extraction(
                extraction_class="client",
                extraction_text="Acme Corp",
                char_interval=lx.data.CharInterval(start_pos=0, end_pos=9),
            ),
            lx.data.Extraction(
                extraction_class="payment_terms",
                extraction_text="Net 30",
                char_interval=lx.data.CharInterval(start_pos=10, end_pos=16),
            ),
        ],
    )


def test_end_to_end_docx_deterministic_edit_roundtrip_and_extract(tmp_path: Path) -> None:
    docx_path = tmp_path / "agreement.docx"
    word = DocxDocument()
    word.add_heading("Consulting Agreement", level=1)
    word.add_paragraph("Client: Acme Corp")
    word.add_paragraph("Effective Date: 2026-07-01")
    word.add_paragraph("Terms: Net 30")
    word.save(str(docx_path))

    # Stage 0: Load DOCX
    doc = load_document(docx_path)
    assert doc.metadata.format == "docx"

    # Stage 1: Deterministic discovery (no LLM)
    schema = discover_schema(doc, strategy="deterministic")
    assert schema.get_field("client") is not None

    # Programmatic customization + disk round-trip
    schema.add_field(SchemaField(name="payment_terms", type="string", required=True))
    schema_json_path = tmp_path / "agreement_schema.json"
    schema_csv_path = tmp_path / "agreement_schema.csv"
    schema.to_json(path=schema_json_path)
    schema.to_csv(path=schema_csv_path)

    reloaded_json = ExtractionSchema.from_json(schema_json_path)
    reloaded_csv = ExtractionSchema.from_csv(schema_csv_path)
    assert reloaded_json.get_field("payment_terms") is not None
    assert reloaded_csv.get_field("payment_terms") is not None

    # Stage 2: Extract using reloaded schema (mocked langextract)
    with patch(
        "doc_extraction.extractor.lx.extract",
        return_value=_make_fake_annotated(doc.text),
    ) as mock_lx:
        result = extract(doc, reloaded_json, model_id="gemini-3.5-flash")

    mock_lx.assert_called_once()
    assert "payment_terms" in mock_lx.call_args.kwargs["prompt_description"]

    result_json_path = tmp_path / "extracted.json"
    result_csv_path = tmp_path / "extracted.csv"
    result.to_json(path=result_json_path)
    result.to_csv(path=result_csv_path)

    parsed_result = json.loads(result_json_path.read_text(encoding="utf-8"))
    assert parsed_result["fields"]["client"] == ["Acme Corp"]
    assert parsed_result["fields"]["payment_terms"] == ["Net 30"]
    assert "Acme Corp" in result_csv_path.read_text(encoding="utf-8")


def test_end_to_end_html_hybrid_and_llm_strategies(tmp_path: Path) -> None:
    html_path = tmp_path / "brief.html"
    html_path.write_text(
        "<html><body><h1>Project Brief</h1><p>Sponsor: Globex</p></body></html>",
        encoding="utf-8",
    )

    def fake_llm(prompt: str) -> str:
        return json.dumps(
            {
                "name": "project_brief",
                "description": "Project brief fields",
                "prompt_description": "Extract sponsor and project title.",
                "fields": [
                    {"name": "sponsor", "type": "string", "required": True},
                    {"name": "project_title", "type": "string", "required": False},
                ],
            }
        )

    hybrid_schema = discover_schema(html_path, strategy="hybrid", llm_caller=fake_llm)
    llm_schema = discover_schema(html_path, strategy="llm", llm_caller=fake_llm)
    assert hybrid_schema.name == "project_brief"
    assert llm_schema.name == "project_brief"

    with patch(
        "doc_extraction.extractor.lx.extract",
        return_value=_make_fake_annotated("Project Brief Sponsor: Globex"),
    ):
        result = extract(html_path, hybrid_schema)
    assert result.schema_name == "project_brief"
    assert len(result.items) == 2


def test_end_to_end_seamless_ollama_workflow() -> None:
    raw = "Client: Acme Corp\nTerms: Net 30\n"

    def fake_ollama_stage1(prompt: str) -> str:
        assert '"examples"' in prompt
        return json.dumps(
            {
                "name": "client_terms",
                "description": "Client terms",
                "prompt_description": "Extract client and payment terms.",
                "fields": [
                    {"name": "client", "type": "string", "required": True},
                    {"name": "payment_terms", "type": "string", "required": True},
                ],
                "examples": [
                    {
                        "text": "Client: Acme Corp\nTerms: Net 30",
                        "extractions": [
                            {"field": "client", "text": "Acme Corp"},
                            {"field": "payment_terms", "text": "Net 30"},
                        ],
                    }
                ],
            }
        )

    # Stage 1 automatically synthesizes grounded examples for Ollama
    schema = discover_schema(
        raw,
        strategy="hybrid",
        model_id="gemma2:2b",
        llm_caller=fake_ollama_stage1,
    )
    assert len(schema.examples) == 1

    # Stage 2 automatically omits output_schema and passes grounded examples
    with patch(
        "doc_extraction.extractor.lx.extract",
        return_value=_make_fake_annotated(raw),
    ) as mock_lx:
        result = extract(raw, schema, model_id="gemma2:2b", model_url="http://localhost:11434")

    assert "output_schema" not in mock_lx.call_args.kwargs
    assert len(mock_lx.call_args.kwargs["examples"]) == 1
    assert result.to_dict()["fields"]["client"] == ["Acme Corp"]

