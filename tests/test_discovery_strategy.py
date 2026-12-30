"""Unit tests for Stage 1 Strategy pattern and explicit strategy enforcement (Task 4.1)."""

import pytest

from doc_extraction.discovery import (
    DeterministicStrategy,
    HybridStrategy,
    LLMStrategy,
    SchemaGenerator,
    SchemaStrategy,
    StrategyType,
    discover_schema,
)
from doc_extraction.models import Document, ExtractionSchema, SchemaField


def test_missing_strategy_raises_type_error() -> None:
    with pytest.raises(TypeError):
        discover_schema("Invoice #123")  # type: ignore[call-arg]

    with pytest.raises(TypeError):
        SchemaGenerator()  # type: ignore[call-arg]


def test_invalid_strategy_raises_value_error() -> None:
    with pytest.raises(ValueError, match="deterministic, llm, hybrid"):
        discover_schema("Invoice #123", strategy="auto")

    with pytest.raises(ValueError):
        SchemaGenerator(strategy=None)  # type: ignore[arg-type]


def test_strategy_resolution_and_custom_strategy_injection() -> None:
    assert isinstance(SchemaGenerator(strategy="deterministic").strategy_impl, DeterministicStrategy)
    assert isinstance(SchemaGenerator(strategy=StrategyType.LLM).strategy_impl, LLMStrategy)
    assert isinstance(SchemaGenerator(strategy="hybrid").strategy_impl, HybridStrategy)

    class CustomStrategy:
        def generate(
            self,
            document: Document,
            *,
            instructions: str | None = None,
            max_fields: int | None = None,
            generate_examples: bool | None = None,
        ) -> ExtractionSchema:
            return ExtractionSchema(
                name="custom",
                fields=[SchemaField(name="custom_field", type="string")],
            )

    assert isinstance(CustomStrategy(), SchemaStrategy)
    schema = discover_schema("hello world", strategy=CustomStrategy())
    assert schema.name == "custom"
    assert [f.name for f in schema.fields] == ["custom_field"]
