"""Strategy interface, StrategyType enum, and grounding helpers for Stage 1."""

from __future__ import annotations

from enum import Enum
from typing import Protocol, runtime_checkable

from doc_extraction.models import (
    Document,
    ExtractionSchema,
    SchemaExample,
    SchemaExampleExtraction,
)


class StrategyType(str, Enum):
    """Supported Stage 1 schema discovery strategies."""

    DETERMINISTIC = "deterministic"
    LLM = "llm"
    HYBRID = "hybrid"


VALID_STRATEGIES: tuple[str, ...] = tuple(s.value for s in StrategyType)


def filter_grounded_examples(examples: list[SchemaExample]) -> list[SchemaExample]:
    """Keep only examples whose extractions appear verbatim in `example.text`.

    Remaining extractions are ordered by first appearance in `example.text`,
    matching `google/langextract`'s prompt alignment expectations.
    """
    cleaned: list[SchemaExample] = []
    for example in examples:
        if not example.text or not example.text.strip():
            continue
        grounded: list[tuple[int, SchemaExampleExtraction]] = []
        for item in example.extractions:
            if not item.text:
                continue
            pos = example.text.find(item.text)
            if pos != -1:
                grounded.append((pos, item))
        if grounded:
            grounded.sort(key=lambda pair: pair[0])
            cleaned.append(
                SchemaExample(
                    text=example.text,
                    extractions=[pair[1] for pair in grounded],
                )
            )
    return cleaned


@runtime_checkable
class SchemaStrategy(Protocol):
    """Strategy interface implemented by all Stage 1 schema generators."""

    def generate(
        self,
        document: Document,
        *,
        instructions: str | None = None,
        max_fields: int | None = None,
        generate_examples: bool | None = None,
    ) -> ExtractionSchema:
        """Analyze a single Document and return an ExtractionSchema."""
        ...
