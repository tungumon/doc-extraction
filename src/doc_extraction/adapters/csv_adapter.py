"""Tabular CSV adapter and disk persistence for ExtractionSchema."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from doc_extraction.models import ExtractionSchema, FieldType, SchemaField

CSV_COLUMNS = ("name", "type", "description", "required", "enum")


def schema_to_csv(schema: ExtractionSchema, path: str | Path | None = None) -> str:
    """Serialize an ExtractionSchema's fields to CSV, optionally writing to disk."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    for field in schema.fields:
        writer.writerow(
            {
                "name": field.name,
                "type": field.type,
                "description": field.description,
                "required": "true" if field.required else "false",
                "enum": "|".join(field.enum) if field.enum else "",
            }
        )
    rendered = buf.getvalue()
    if path is not None:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
    return rendered


def schema_from_csv(
    source: str | Path,
    *,
    name: str = "extracted_document",
) -> ExtractionSchema:
    """Reconstruct an ExtractionSchema from a CSV file path or CSV string."""
    if isinstance(source, Path):
        raw_csv = source.read_text(encoding="utf-8")
    elif isinstance(source, str):
        if "\n" not in source and Path(source).is_file():
            raw_csv = Path(source).read_text(encoding="utf-8")
        else:
            raw_csv = source
    else:
        raise TypeError(
            f"Unsupported CSV schema source type {type(source).__name__!r}."
        )

    reader = csv.DictReader(io.StringIO(raw_csv))
    fields: list[SchemaField] = []
    for row in reader:
        field_name = (row.get("name") or "").strip()
        if not field_name:
            continue
        raw_type = (row.get("type") or "string").strip() or "string"
        field_type: FieldType = (
            raw_type  # type: ignore[assignment]
            if raw_type in ("string", "number", "integer", "boolean", "date", "array", "object")
            else "string"
        )
        raw_required = (row.get("required") or "").strip().lower()
        required = raw_required in ("true", "1", "yes")
        raw_enum = (row.get("enum") or "").strip()
        enum_vals = [v.strip() for v in raw_enum.split("|") if v.strip()] if raw_enum else None
        fields.append(
            SchemaField(
                name=field_name,
                type=field_type,
                description=(row.get("description") or "").strip(),
                required=required,
                enum=enum_vals,
            )
        )

    return ExtractionSchema(name=name, fields=fields)
