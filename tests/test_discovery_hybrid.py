"""Unit tests for HybridStrategy combining deterministic cues and LLM refinement (Task 4.4)."""

import json
from pathlib import Path

from doc_extraction.discovery import discover_schema


def test_hybrid_strategy_passes_deterministic_cues_to_llm(tmp_path: Path) -> None:
    md_path = tmp_path / "invoice.md"
    md_path.write_text(
        "# Commercial Invoice\n\n"
        "Invoice Number: INV-77\n"
        "Due Date: 2026-09-30\n\n"
        "| Item | Amount |\n"
        "| --- | --- |\n"
        "| Consulting | $3,500.00 |\n",
        encoding="utf-8",
    )

    captured_prompts: list[str] = []

    def fake_llm(prompt: str) -> str:
        captured_prompts.append(prompt)
        return json.dumps(
            {
                "name": "commercial_invoice",
                "description": "Refined invoice schema",
                "prompt_description": "Extract invoice number, due date, and line items.",
                "fields": [
                    {"name": "invoice_number", "type": "string", "required": True},
                    {"name": "due_date", "type": "date", "required": True},
                    {"name": "line_item_amount", "type": "number", "required": False},
                ],
            }
        )

    schema = discover_schema(
        md_path,
        strategy="hybrid",
        instructions="Prefer snake_case accounting terms",
        llm_caller=fake_llm,
    )

    assert len(captured_prompts) == 1
    prompt = captured_prompts[0]
    # Deterministic headings, table headers, and candidate fields were injected into LLM prompt
    assert "Commercial Invoice" in prompt
    assert "invoice_number" in prompt
    assert "Consulting" in prompt
    assert "Prefer snake_case accounting terms" in prompt

    assert schema.name == "commercial_invoice"
    assert [f.name for f in schema.fields] == ["invoice_number", "due_date", "line_item_amount"]


def test_hybrid_strategy_falls_back_to_deterministic_examples_for_ollama() -> None:
    def fake_llm_no_examples(prompt: str) -> str:
        assert '"examples"' in prompt
        return json.dumps(
            {
                "name": "invoice",
                "description": "Invoice",
                "prompt_description": "Extract invoice fields.",
                "fields": [
                    {"name": "invoice_number", "type": "string", "required": True},
                ],
                "examples": [],
            }
        )

    schema = discover_schema(
        "Invoice Number: INV-505\nTotal: $99.00\n",
        strategy="hybrid",
        model_id="gemma2:2b",
        llm_caller=fake_llm_no_examples,
    )
    assert len(schema.examples) == 1
    assert any(e.text == "INV-505" for e in schema.examples[0].extractions)

