"""Stage 1 schema discovery entry points enforcing explicit strategy selection."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from doc_extraction.discovery.base import (
    VALID_STRATEGIES,
    SchemaStrategy,
    StrategyType,
    filter_grounded_examples,
)
from doc_extraction.discovery.deterministic import DeterministicStrategy
from doc_extraction.discovery.hybrid import HybridStrategy
from doc_extraction.discovery.llm import (
    DEFAULT_MAX_SAMPLE_CHARS,
    DEFAULT_MODEL_ID,
    LLMStrategy,
)
from doc_extraction.loaders import load_document
from doc_extraction.models import Document, ExtractionSchema


def _resolve_strategy(
    strategy: StrategyType | str | SchemaStrategy,
    *,
    model_id: str = DEFAULT_MODEL_ID,
    api_key: str | None = None,
    model_url: str | None = None,
    provider: str | None = None,
    provider_kwargs: dict[str, Any] | None = None,
    model: Any | None = None,
    llm_caller: Callable[[str], str] | None = None,
    max_sample_chars: int = DEFAULT_MAX_SAMPLE_CHARS,
    generate_examples: bool | None = None,
) -> SchemaStrategy:
    if isinstance(strategy, SchemaStrategy) and not isinstance(strategy, (str, StrategyType)):
        return strategy

    if isinstance(strategy, StrategyType):
        strategy_key = strategy.value
    elif isinstance(strategy, str):
        strategy_key = strategy.strip().lower()
    else:
        raise ValueError(
            f"Invalid strategy {strategy!r}. Must be one of: {', '.join(VALID_STRATEGIES)} "
            "or a SchemaStrategy instance."
        )

    if strategy_key == StrategyType.DETERMINISTIC.value:
        return DeterministicStrategy()
    if strategy_key == StrategyType.LLM.value:
        return LLMStrategy(
            model_id=model_id,
            api_key=api_key,
            model_url=model_url,
            provider=provider,
            provider_kwargs=provider_kwargs,
            model=model,
            llm_caller=llm_caller,
            max_sample_chars=max_sample_chars,
            generate_examples=generate_examples,
        )
    if strategy_key == StrategyType.HYBRID.value:
        return HybridStrategy(
            model_id=model_id,
            api_key=api_key,
            model_url=model_url,
            provider=provider,
            provider_kwargs=provider_kwargs,
            model=model,
            llm_caller=llm_caller,
            max_sample_chars=max_sample_chars,
            generate_examples=generate_examples,
        )

    raise ValueError(
        f"Unknown strategy {strategy!r}. Valid strategies are: {', '.join(VALID_STRATEGIES)}."
    )


class SchemaGenerator:
    """Stage 1 orchestrator requiring an explicitly chosen discovery strategy."""

    def __init__(
        self,
        *,
        strategy: StrategyType | str | SchemaStrategy,
        model_id: str = DEFAULT_MODEL_ID,
        api_key: str | None = None,
        model_url: str | None = None,
        provider: str | None = None,
        provider_kwargs: dict[str, Any] | None = None,
        model: Any | None = None,
        llm_caller: Callable[[str], str] | None = None,
        max_sample_chars: int = DEFAULT_MAX_SAMPLE_CHARS,
        generate_examples: bool | None = None,
    ) -> None:
        if strategy is None:
            raise ValueError(
                f"`strategy` is required. Choose one of: {', '.join(VALID_STRATEGIES)}."
            )
        self.generate_examples = generate_examples
        self.strategy_impl = _resolve_strategy(
            strategy,
            model_id=model_id,
            api_key=api_key,
            model_url=model_url,
            provider=provider,
            provider_kwargs=provider_kwargs,
            model=model,
            llm_caller=llm_caller,
            max_sample_chars=max_sample_chars,
            generate_examples=generate_examples,
        )

    def generate(
        self,
        document: str | Path | Document,
        *,
        instructions: str | None = None,
        max_fields: int | None = None,
        generate_examples: bool | None = None,
    ) -> ExtractionSchema:
        """Load (if needed) and generate an ExtractionSchema for a single document."""
        doc = load_document(document)
        effective_examples = (
            self.generate_examples if generate_examples is None else generate_examples
        )
        return self.strategy_impl.generate(
            doc,
            instructions=instructions,
            max_fields=max_fields,
            generate_examples=effective_examples,
        )


def discover_schema(
    document: str | Path | Document,
    *,
    strategy: StrategyType | str | SchemaStrategy,
    instructions: str | None = None,
    max_fields: int | None = None,
    generate_examples: bool | None = None,
    model_id: str = DEFAULT_MODEL_ID,
    api_key: str | None = None,
    model_url: str | None = None,
    provider: str | None = None,
    provider_kwargs: dict[str, Any] | None = None,
    model: Any | None = None,
    llm_caller: Callable[[str], str] | None = None,
    max_sample_chars: int = DEFAULT_MAX_SAMPLE_CHARS,
) -> ExtractionSchema:
    """Discover an ExtractionSchema for a single document using an explicit strategy."""
    generator = SchemaGenerator(
        strategy=strategy,
        model_id=model_id,
        api_key=api_key,
        model_url=model_url,
        provider=provider,
        provider_kwargs=provider_kwargs,
        model=model,
        llm_caller=llm_caller,
        max_sample_chars=max_sample_chars,
        generate_examples=generate_examples,
    )
    return generator.generate(
        document,
        instructions=instructions,
        max_fields=max_fields,
        generate_examples=generate_examples,
    )


__all__ = [
    "DeterministicStrategy",
    "HybridStrategy",
    "LLMStrategy",
    "SchemaGenerator",
    "SchemaStrategy",
    "StrategyType",
    "VALID_STRATEGIES",
    "discover_schema",
    "filter_grounded_examples",
]
