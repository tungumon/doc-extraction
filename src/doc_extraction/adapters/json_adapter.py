"""JSON Schema adapter and disk persistence for ExtractionSchema."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from doc_extraction.models import (
    ExtractionSchema,
    FieldType,
    SchemaExample,
    SchemaField,
)

_FIELD_TYPE_TO_JSON: dict[FieldType, dict[str, Any]] = {
    "string": {"type": "string"},
    "number": {"type": "number"},
    "integer": {"type": "integer"},
    "boolean": {"type": "boolean"},
    "date": {"type": "string", "format": "date"},
    "array": {"type": "array", "items": {"type": "string"}},
    "object": {"type": "object"},
}


def schema_to_json_dict(schema: ExtractionSchema) -> dict[str, Any]:
    """Convert an ExtractionSchema into a JSON Schema dict with lossless metadata."""
    properties: dict[str, Any] = {}
    required: list[str] = []

    for field in schema.fields:
        prop = dict(_FIELD_TYPE_TO_JSON.get(field.type, {"type": "string"}))
        if field.description:
            prop["description"] = field.description
        if field.enum is not None:
            prop["enum"] = list(field.enum)
        if field.attributes:
            prop["x-attributes"] = dict(field.attributes)
        properties[field.name] = prop
        if field.required:
            required.append(field.name)

    payload: dict[str, Any] = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": schema.name,
        "type": "object",
        "properties": properties,
    }
    if schema.description:
        payload["description"] = schema.description
    if required:
        payload["required"] = required

    ext_meta: dict[str, Any] = {}
    if schema.prompt_description:
        ext_meta["prompt_description"] = schema.prompt_description
    if schema.examples:
        ext_meta["examples"] = [ex.model_dump() for ex in schema.examples]
    if ext_meta:
        payload["x-doc-extraction"] = ext_meta

    return payload


def schema_to_json(
    schema: ExtractionSchema,
    path: str | Path | None = None,
    *,
    indent: int = 2,
) -> str:
    """Serialize an ExtractionSchema to JSON Schema text, optionally writing to disk."""
    rendered = json.dumps(schema_to_json_dict(schema), indent=indent)
    if path is not None:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered + "\n", encoding="utf-8")
    return rendered


def _json_prop_to_field_type(prop: dict[str, Any]) -> FieldType:
    json_type = prop.get("type", "string")
    if json_type == "string" and prop.get("format") == "date":
        return "date"
    if json_type in ("string", "number", "integer", "boolean", "array", "object"):
        return json_type  # type: ignore[return-value]
    return "string"


def schema_from_json(source: str | Path | dict[str, Any]) -> ExtractionSchema:
    """Reconstruct an ExtractionSchema from a JSON file path, JSON string, or dict."""
    if isinstance(source, dict):
        data = source
    elif isinstance(source, Path):
        data = json.loads(source.read_text(encoding="utf-8"))
    elif isinstance(source, str):
        stripped = source.strip()
        if stripped.startswith("{"):
            data = json.loads(stripped)
        else:
            path = Path(source)
            data = json.loads(path.read_text(encoding="utf-8"))
    else:
        raise TypeError(
            f"Unsupported JSON schema source type {type(source).__name__!r}."
        )

    required_set = set(data.get("required", []))
    fields: list[SchemaField] = []
    for name, prop in data.get("properties", {}).items():
        if not isinstance(prop, dict):
            continue
        fields.append(
            SchemaField(
                name=name,
                type=_json_prop_to_field_type(prop),
                description=prop.get("description", ""),
                required=name in required_set,
                enum=prop.get("enum"),
                attributes=prop.get("x-attributes", {}),
            )
        )

    ext_meta = data.get("x-doc-extraction", {})
    examples = [
        SchemaExample.model_validate(ex) for ex in ext_meta.get("examples", [])
    ]

    return ExtractionSchema(
        name=data.get("title", "extracted_document"),
        description=data.get("description", ""),
        prompt_description=ext_meta.get("prompt_description", ""),
        fields=fields,
        examples=examples,
    )
