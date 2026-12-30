"""Adapters for ExtractionSchema and ExtractionResult."""

from doc_extraction.adapters.csv_adapter import schema_from_csv, schema_to_csv
from doc_extraction.adapters.json_adapter import (
    schema_from_json,
    schema_to_json,
    schema_to_json_dict,
)
from doc_extraction.adapters.langextract_adapter import schema_to_langextract
from doc_extraction.adapters.result_adapter import (
    result_to_csv,
    result_to_dict,
    result_to_json,
)

__all__ = [
    "result_to_csv",
    "result_to_dict",
    "result_to_json",
    "schema_from_csv",
    "schema_from_json",
    "schema_to_csv",
    "schema_to_json",
    "schema_to_json_dict",
    "schema_to_langextract",
]
