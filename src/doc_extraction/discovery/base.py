"""Strategy interface and StrategyType enum for Stage 1 schema discovery."""

from __future__ import annotations

from enum import Enum
from typing import Protocol, runtime_checkable

from doc_extraction.models import Document, ExtractionSchema


class StrategyType(str, Enum):
    """Supported Stage 1 schema discovery strategies."""

    DETERMINISTIC = "deterministic"
    LLM = "llm"
    HYBRID = "hybrid"


VALID_STRATEGIES: tuple[str, ...] = tuple(s.value for s in StrategyType)


@runtime_checkable
class SchemaStrategy(Protocol):
    """Strategy interface implemented by all Stage 1 schema generators."""

    def generate(
        self,
        document: Document,
        *,
        instructions: str | None = None,
        max_fields: int | None = None,
    ) -> ExtractionSchema:
        """Analyze a single Document and return an ExtractionSchema."""
        ...
