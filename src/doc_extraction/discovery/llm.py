"""LLM-backed schema discovery strategy using google/langextract's model providers."""

from __future__ import annotations

import json
import re
from typing import Any, Callable

from langextract import factory as lx_factory

from doc_extraction.discovery.base import filter_grounded_examples
from doc_extraction.models import Document, ExtractionSchema
from doc_extraction.providers import provider_supports_output_schema

DEFAULT_MODEL_ID = "gemini-3.5-flash"
DEFAULT_MAX_SAMPLE_CHARS = 12_000

_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)


def sample_document_text(text: str, max_chars: int = DEFAULT_MAX_SAMPLE_CHARS) -> str:
    """Sample head, middle, and tail excerpts when a document exceeds `max_chars`."""
    if len(text) <= max_chars:
        return text

    marker = "\n\n[... excerpt omitted ...]\n\n"
    budget = max(max_chars - 2 * len(marker), 300)
    slice_len = budget // 3
    head = text[:slice_len]
    mid_start = max((len(text) - slice_len) // 2, slice_len)
    middle = text[mid_start : mid_start + slice_len]
    tail = text[-slice_len:]
    return f"{head}{marker}{middle}{marker}{tail}"


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    """Parse a JSON object from raw LLM output (handling optional markdown fences)."""
    cleaned = raw_text.strip()
    fence_match = _FENCE_RE.search(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("LLM schema discovery response must be a JSON object.")
    return data


def _build_discovery_prompt(
    document: Document,
    *,
    sampled_text: str,
    instructions: str | None = None,
    max_fields: int | None = None,
    candidate_context: str | None = None,
    include_examples: bool = False,
) -> str:
    lines = [
        "You are an expert information-extraction architect.",
        "Analyze the document below and design a concise, high-value extraction schema "
        "identifying the key entities, keywords, and fields to extract.",
        "",
        "Return ONLY a valid JSON object matching this exact structure:",
        "{",
        '  "name": "<short_snake_case_schema_name>",',
        '  "description": "<one-sentence summary of the document type>",',
        '  "prompt_description": "<clear extraction instructions for langextract>",',
        '  "fields": [',
        "    {",
        '      "name": "<snake_case_field_name>",',
        '      "type": "string|number|integer|boolean|date|array|object",',
        '      "description": "<what to extract>",',
        '      "required": true|false,',
        '      "enum": null or ["allowed1", "allowed2"]',
        "    }",
        "  ]" + ("," if include_examples else ""),
    ]
    if include_examples:
        lines.extend(
            [
                '  "examples": [',
                "    {",
                '      "text": "<short verbatim excerpt from the document>",',
                '      "extractions": [',
                '        {"field": "<matching_field_name>", "text": "<exact verbatim substring from text>"}',
                "      ]",
                "    }",
                "  ]",
            ]
        )
    lines.append("}")

    if include_examples:
        lines.append(
            "\nInclude 1-2 short grounded examples in `examples`. Every extraction's `text` "
            "MUST be an exact verbatim substring of that example's `text` in order of appearance."
        )
    if max_fields is not None:
        lines.append(f"\nLimit the schema to at most {max_fields} fields.")
    if instructions:
        lines.append(f"\nUser guidance: {instructions}")
    if candidate_context:
        lines.append(
            "\nPre-detected deterministic structural cues and candidate fields "
            "(refine, deduplicate, rename, and enrich these as appropriate):\n"
            f"{candidate_context}"
        )
    lines.append(f"\nDocument format: {document.metadata.format}")
    lines.append("Document excerpt:\n---")
    lines.append(sampled_text)
    lines.append("---")
    return "\n".join(lines)


class LLMStrategy:
    """Schema discovery strategy backed by google/langextract's LLM provider factory."""

    def __init__(
        self,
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
    ) -> None:
        self.model_id = model_id
        self.api_key = api_key
        self.model_url = model_url
        self.provider = provider
        self.provider_kwargs = dict(provider_kwargs or {})
        self._model = model
        self._llm_caller = llm_caller
        self.max_sample_chars = max_sample_chars
        self.generate_examples = generate_examples

    def _should_generate_examples(self, override: bool | None) -> bool:
        effective = self.generate_examples if override is None else override
        if effective is not None:
            return effective
        return not provider_supports_output_schema(self.model_id, self.provider)

    def _call_llm(self, prompt: str) -> str:
        if self._llm_caller is not None:
            return self._llm_caller(prompt)

        model = self._model
        if model is None:
            kwargs = dict(self.provider_kwargs)
            if self.api_key is not None:
                kwargs["api_key"] = self.api_key
            if self.model_url is not None:
                kwargs["model_url"] = self.model_url
            config = lx_factory.ModelConfig(
                model_id=self.model_id,
                provider=self.provider,
                provider_kwargs=kwargs,
            )
            model = lx_factory.create_model(config)

        outputs = list(model.infer([prompt]))
        if not outputs or not outputs[0]:
            raise RuntimeError("LLM returned no output during schema discovery.")
        first = outputs[0][0]
        return str(getattr(first, "output", first))

    def generate(
        self,
        document: Document,
        *,
        instructions: str | None = None,
        max_fields: int | None = None,
        generate_examples: bool | None = None,
        candidate_context: str | None = None,
    ) -> ExtractionSchema:
        include_examples = self._should_generate_examples(generate_examples)
        sampled = sample_document_text(document.text, max_chars=self.max_sample_chars)
        prompt = _build_discovery_prompt(
            document,
            sampled_text=sampled,
            instructions=instructions,
            max_fields=max_fields,
            candidate_context=candidate_context,
            include_examples=include_examples,
        )
        raw_response = self._call_llm(prompt)
        parsed = _extract_json_object(raw_response)
        schema = ExtractionSchema.model_validate(parsed)
        if max_fields is not None and max_fields > 0:
            schema.fields = schema.fields[:max_fields]
        if schema.examples:
            schema.examples = filter_grounded_examples(schema.examples)
        return schema
