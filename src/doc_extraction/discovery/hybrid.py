"""Hybrid schema discovery strategy combining deterministic cues with LLM refinement."""

from __future__ import annotations

import json
from typing import Any, Callable

from doc_extraction.discovery.deterministic import DeterministicStrategy
from doc_extraction.discovery.llm import (
    DEFAULT_MAX_SAMPLE_CHARS,
    DEFAULT_MODEL_ID,
    LLMStrategy,
)
from doc_extraction.models import Document, ExtractionSchema


class HybridStrategy:
    """Runs DeterministicStrategy first, then refines candidates with LLMStrategy."""

    def __init__(
        self,
        *,
        deterministic_strategy: DeterministicStrategy | None = None,
        llm_strategy: LLMStrategy | None = None,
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
        self.deterministic_strategy = deterministic_strategy or DeterministicStrategy()
        self.llm_strategy = llm_strategy or LLMStrategy(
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
        document: Document,
        *,
        instructions: str | None = None,
        max_fields: int | None = None,
        generate_examples: bool | None = None,
    ) -> ExtractionSchema:
        should_generate_examples = self.llm_strategy._should_generate_examples(
            generate_examples
        )
        preliminary = self.deterministic_strategy.generate(
            document,
            instructions=instructions,
            max_fields=None,
            generate_examples=should_generate_examples,
        )
        candidate_payload = {
            "headings": document.metadata.headings,
            "table_headers": document.metadata.table_headers,
            "candidate_fields": [f.model_dump() for f in preliminary.fields],
        }
        candidate_context = json.dumps(candidate_payload, indent=2)
        schema = self.llm_strategy.generate(
            document,
            instructions=instructions,
            max_fields=max_fields,
            generate_examples=should_generate_examples,
            candidate_context=candidate_context,
        )
        if should_generate_examples and not schema.examples and preliminary.examples:
            schema.examples = preliminary.examples
        return schema
