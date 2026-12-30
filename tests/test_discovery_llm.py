"""Unit tests for LLMStrategy with mocked LLM responses (Task 4.3)."""

import json
from types import SimpleNamespace

from doc_extraction.discovery import discover_schema
from doc_extraction.discovery.llm import LLMStrategy, sample_document_text


def test_sample_document_text_truncates_long_documents() -> None:
    long_text = "A" * 500 + "B" * 500 + "C" * 500
    sampled = sample_document_text(long_text, max_chars=400)
    assert len(sampled) <= 450
    assert "[... excerpt omitted ...]" in sampled
    assert sampled.startswith("A")
    assert sampled.endswith("C")


def test_llm_strategy_parses_fenced_json_and_passes_instructions() -> None:
    captured_prompts: list[str] = []

    def fake_llm(prompt: str) -> str:
        captured_prompts.append(prompt)
        payload = {
            "name": "lease_agreement",
            "description": "Residential lease contract",
            "prompt_description": "Extract lease parties, dates, and monthly rent.",
            "fields": [
                {"name": "landlord", "type": "string", "description": "Property owner", "required": True},
                {"name": "monthly_rent", "type": "number", "description": "Rent amount", "required": True},
                {"name": "start_date", "type": "date", "description": "Lease start date", "required": False},
            ],
        }
        return f"```json\n{json.dumps(payload)}\n```"

    schema = discover_schema(
        "This lease between Alice and Bob starts 2026-07-01 at $2000/month.",
        strategy="llm",
        instructions="Focus on parties, dates, and rent",
        max_fields=2,
        llm_caller=fake_llm,
    )

    assert len(captured_prompts) == 1
    assert "Focus on parties, dates, and rent" in captured_prompts[0]
    assert "at most 2 fields" in captured_prompts[0]
    assert schema.name == "lease_agreement"
    assert len(schema.fields) == 2
    assert [f.name for f in schema.fields] == ["landlord", "monthly_rent"]


def test_llm_strategy_supports_injected_langextract_model() -> None:
    class FakeLangExtractModel:
        def infer(self, batch_prompts):
            assert len(batch_prompts) == 1
            body = json.dumps(
                {
                    "name": "press_release",
                    "description": "Company announcement",
                    "prompt_description": "Extract company and announcement date.",
                    "fields": [
                        {"name": "company", "type": "string", "description": "Announcing company"}
                    ],
                }
            )
            yield [SimpleNamespace(output=body)]

    strategy = LLMStrategy(model=FakeLangExtractModel())
    schema = discover_schema("Acme Corp announced a new product today.", strategy=strategy)
    assert schema.name == "press_release"
    assert schema.fields[0].name == "company"
