"""Stage 2 decoupled extraction engine wrapping google/langextract."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import langextract as lx

from doc_extraction.discovery.llm import DEFAULT_MODEL_ID
from doc_extraction.loaders import load_document
from doc_extraction.models import (
    Document,
    ExtractedItem,
    ExtractionResult,
    ExtractionSchema,
    LangExtractConfig,
)
from doc_extraction.providers import provider_supports_output_schema


def _normalize_extractions(
    annotated_doc: Any,
    *,
    grounded_only: bool = False,
) -> list[ExtractedItem]:
    raw_extractions = getattr(annotated_doc, "extractions", None) or []
    items: list[ExtractedItem] = []
    for ext in raw_extractions:
        interval = getattr(ext, "char_interval", None)
        char_start = getattr(interval, "start_pos", None) if interval is not None else None
        char_end = getattr(interval, "end_pos", None) if interval is not None else None
        grounded = interval is not None and char_start is not None and char_end is not None
        if grounded_only and not grounded:
            continue
        attrs = getattr(ext, "attributes", None) or {}
        items.append(
            ExtractedItem(
                field=str(getattr(ext, "extraction_class", "")),
                text=str(getattr(ext, "extraction_text", "")),
                attributes=dict(attrs),
                char_start=char_start,
                char_end=char_end,
                grounded=grounded,
            )
        )
    return items


class Extractor:
    """Decoupled Stage 2 extractor delegating to google/langextract."""

    def __init__(
        self,
        *,
        model_id: str = DEFAULT_MODEL_ID,
        api_key: str | None = None,
        model_url: str | None = None,
        include_output_schema: bool | None = None,
        default_langextract_kwargs: dict[str, Any] | None = None,
    ) -> None:
        self.model_id = model_id
        self.api_key = api_key
        self.model_url = model_url
        self.include_output_schema = include_output_schema
        self.default_langextract_kwargs = dict(default_langextract_kwargs or {})

    def extract(
        self,
        document: str | Path | Document,
        schema: ExtractionSchema | LangExtractConfig,
        *,
        grounded_only: bool = False,
        **langextract_kwargs: Any,
    ) -> ExtractionResult:
        """Run google/langextract on `document` using `schema` (Stage 1 optional)."""
        doc = load_document(document)

        call_kwargs: dict[str, Any] = dict(self.default_langextract_kwargs)
        call_kwargs.setdefault("model_id", self.model_id)
        if self.api_key is not None:
            call_kwargs.setdefault("api_key", self.api_key)
        if self.model_url is not None:
            call_kwargs.setdefault("model_url", self.model_url)
        call_kwargs.update(langextract_kwargs)

        effective_model_id = call_kwargs.get("model_id")
        config_obj = call_kwargs.get("config")
        effective_provider = getattr(config_obj, "provider", None) if config_obj is not None else None
        if config_obj is not None and getattr(config_obj, "model_id", None):
            effective_model_id = config_obj.model_id

        if self.include_output_schema is None:
            use_output_schema = provider_supports_output_schema(
                effective_model_id,
                effective_provider,
            )
        else:
            use_output_schema = self.include_output_schema

        if isinstance(schema, ExtractionSchema):
            schema_name = schema.name
            lx_config = schema.to_langextract(
                include_output_schema=use_output_schema
            )
        elif isinstance(schema, LangExtractConfig):
            schema_name = "custom_langextract_config"
            lx_config = schema
        else:
            raise TypeError(
                f"Expected ExtractionSchema or LangExtractConfig, got {type(schema).__name__!r}."
            )

        if lx_config.examples:
            call_kwargs.setdefault("examples", lx_config.examples)
        if use_output_schema and lx_config.output_schema is not None:
            call_kwargs.setdefault("output_schema", lx_config.output_schema)

        if "output_schema" not in call_kwargs and not call_kwargs.get("examples"):
            raise ValueError(
                f"Model/provider '{effective_model_id or effective_provider}' does not use "
                "`output_schema`, so google/langextract requires at least one few-shot "
                "SchemaExample. Generate examples in Stage 1 with `generate_examples=True` "
                "(auto-enabled for Ollama) or attach SchemaExample entries to `schema.examples`."
            )

        annotated = lx.extract(
            text_or_documents=doc.text,
            prompt_description=lx_config.prompt_description,
            **call_kwargs,
        )

        # lx.extract may return a single AnnotatedDocument or a list
        if isinstance(annotated, list):
            annotated_doc = annotated[0] if annotated else None
        else:
            annotated_doc = annotated

        items = (
            _normalize_extractions(annotated_doc, grounded_only=grounded_only)
            if annotated_doc is not None
            else []
        )
        return ExtractionResult(
            schema_name=schema_name,
            items=items,
            raw_document=annotated_doc,
        )


def extract(
    document: str | Path | Document,
    schema: ExtractionSchema | LangExtractConfig,
    *,
    model_id: str = DEFAULT_MODEL_ID,
    api_key: str | None = None,
    model_url: str | None = None,
    include_output_schema: bool | None = None,
    grounded_only: bool = False,
    **langextract_kwargs: Any,
) -> ExtractionResult:
    """Convenience function to run decoupled Stage 2 extraction via google/langextract."""
    extractor = Extractor(
        model_id=model_id,
        api_key=api_key,
        model_url=model_url,
        include_output_schema=include_output_schema,
    )
    return extractor.extract(
        document,
        schema,
        grounded_only=grounded_only,
        **langextract_kwargs,
    )
