"""google/langextract adapter for ExtractionSchema."""

from __future__ import annotations

from typing import Any

import langextract as lx

from doc_extraction.models import ExtractionSchema, LangExtractConfig, SchemaField


def _build_prompt_description(schema: ExtractionSchema) -> str:
    """Build a clear LangExtract prompt_description from the schema and its fields."""
    base = schema.prompt_description.strip()
    if not base:
        if schema.description.strip():
            base = f"Extract structured information for {schema.name}: {schema.description.strip()}"
        else:
            base = f"Extract the following fields from the document ({schema.name}) using exact text from the source."

    if not schema.fields:
        return base

    lines = [base, "", "Fields to extract:"]
    for field in schema.fields:
        parts = [f"- {field.name} ({field.type})"]
        if field.description:
            parts.append(f": {field.description}")
        if field.enum:
            parts.append(f" [allowed values: {', '.join(field.enum)}]")
        if field.required:
            parts.append(" [required]")
        lines.append("".join(parts))
    return "\n".join(lines)


def _field_to_item_schema(field: SchemaField) -> dict[str, Any]:
    """Convert a SchemaField to a langextract extraction_item_schema dict."""
    attributes: dict[str, dict[str, Any]] = {}
    if field.enum:
        attributes["normalized_value"] = {"type": "string", "enum": list(field.enum)}
    for attr_name, attr_desc in field.attributes.items():
        attr_schema: dict[str, Any] = {"type": "string"}
        if attr_desc:
            attr_schema["description"] = attr_desc
        attributes[attr_name] = attr_schema

    return lx.schema.extraction_item_schema(
        field.name,
        attributes=attributes or None,
    )


def _build_examples(schema: ExtractionSchema) -> list[lx.data.ExampleData]:
    """Convert tool-agnostic SchemaExample items into langextract ExampleData."""
    examples: list[lx.data.ExampleData] = []
    for example in schema.examples:
        lx_extractions = [
            lx.data.Extraction(
                extraction_class=item.field,
                extraction_text=item.text,
                attributes=dict(item.attributes) if item.attributes else None,
            )
            for item in example.extractions
        ]
        examples.append(
            lx.data.ExampleData(text=example.text, extractions=lx_extractions)
        )
    return examples


def schema_to_langextract(
    schema: ExtractionSchema,
    *,
    include_output_schema: bool = True,
) -> LangExtractConfig:
    """Convert an ExtractionSchema into a google/langextract-ready LangExtractConfig."""
    prompt_description = _build_prompt_description(schema)

    output_schema: dict[str, Any] | None = None
    if include_output_schema and schema.fields:
        item_schemas = [_field_to_item_schema(f) for f in schema.fields]
        output_schema = lx.schema.extractions_schema(*item_schemas)
        lx.schema.validate_output_schema(output_schema)

    examples = _build_examples(schema)
    return LangExtractConfig(
        prompt_description=prompt_description,
        output_schema=output_schema,
        examples=examples,
    )
