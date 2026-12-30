"""JSON and CSV adapters for Stage 2 ExtractionResult."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

from doc_extraction.models import ExtractionResult

RESULT_CSV_COLUMNS = ("field", "text", "attributes", "char_start", "char_end", "grounded")


def result_to_dict(result: ExtractionResult) -> dict[str, Any]:
    """Return a JSON-serializable dictionary representation of an ExtractionResult."""
    grouped: dict[str, list[str]] = {}
    for item in result.items:
        grouped.setdefault(item.field, []).append(item.text)
    return {
        "schema_name": result.schema_name,
        "fields": grouped,
        "items": [item.model_dump() for item in result.items],
    }


def result_to_json(
    result: ExtractionResult,
    path: str | Path | None = None,
    *,
    indent: int = 2,
) -> str:
    """Serialize an ExtractionResult to JSON, optionally writing to disk."""
    rendered = json.dumps(result_to_dict(result), indent=indent)
    if path is not None:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered + "\n", encoding="utf-8")
    return rendered


def result_to_csv(result: ExtractionResult, path: str | Path | None = None) -> str:
    """Serialize an ExtractionResult's extracted items to CSV, optionally writing to disk."""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=RESULT_CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    for item in result.items:
        writer.writerow(
            {
                "field": item.field,
                "text": item.text,
                "attributes": json.dumps(item.attributes, sort_keys=True) if item.attributes else "",
                "char_start": "" if item.char_start is None else item.char_start,
                "char_end": "" if item.char_end is None else item.char_end,
                "grounded": "true" if item.grounded else "false",
            }
        )
    rendered = buf.getvalue()
    if path is not None:
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
    return rendered
