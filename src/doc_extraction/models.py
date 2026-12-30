"""Core data models and exceptions for doc_extraction."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

FieldType = Literal[
    "string",
    "number",
    "integer",
    "boolean",
    "date",
    "array",
    "object",
]


class DocExtractionError(Exception):
    """Base exception for doc_extraction errors."""


class UnsupportedDocumentFormatError(DocExtractionError):
    """Raised when a document file extension or format is not supported."""

    def __init__(self, format_or_ext: str, supported: tuple[str, ...]) -> None:
        self.format_or_ext = format_or_ext
        self.supported = supported
        supported_list = ", ".join(supported)
        super().__init__(
            f"Unsupported document format '{format_or_ext}'. "
            f"Supported formats: {supported_list}."
        )


class EmptyDocumentError(DocExtractionError):
    """Raised when a loaded document contains no extractable text."""


class DocumentMetadata(BaseModel):
    """Structural cues and provenance captured during document ingestion."""

    source: str | None = None
    format: str = "text"
    headings: list[str] = Field(default_factory=list)
    key_values: dict[str, str] = Field(default_factory=dict)
    table_headers: list[list[str]] = Field(default_factory=list)
    extra: dict[str, Any] = Field(default_factory=dict)


class Document(BaseModel):
    """Normalized document representation passed across ingestion, Stage 1, and Stage 2."""

    text: str
    metadata: DocumentMetadata = Field(default_factory=DocumentMetadata)

    @field_validator("text")
    @classmethod
    def _validate_non_empty_text(cls, value: str) -> str:
        if not value or not value.strip():
            raise EmptyDocumentError("Document text must not be empty.")
        return value


class SchemaField(BaseModel):
    """Definition of a single extractable field/entity class in an ExtractionSchema."""

    name: str
    type: FieldType = "string"
    description: str = ""
    required: bool = False
    enum: list[str] | None = None
    attributes: dict[str, str] = Field(default_factory=dict)

    @field_validator("name")
    @classmethod
    def _validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("SchemaField.name must not be empty.")
        return cleaned


class SchemaExampleExtraction(BaseModel):
    """Tool-agnostic representation of a single extraction in a few-shot example."""

    field: str
    text: str
    attributes: dict[str, Any] = Field(default_factory=dict)


class SchemaExample(BaseModel):
    """Tool-agnostic few-shot example used when targeting langextract."""

    text: str
    extractions: list[SchemaExampleExtraction] = Field(default_factory=list)


class LangExtractConfig(BaseModel):
    """Configuration payload ready to feed into google/langextract."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    prompt_description: str
    output_schema: dict[str, Any] | None = None
    examples: list[Any] = Field(default_factory=list)


class ExtractionSchema(BaseModel):
    """Tool-agnostic, programmatically editable extraction schema."""

    name: str = "extracted_document"
    description: str = ""
    prompt_description: str = ""
    fields: list[SchemaField] = Field(default_factory=list)
    examples: list[SchemaExample] = Field(default_factory=list)

    def add_field(self, field: SchemaField) -> ExtractionSchema:
        """Append a SchemaField to this schema (mutates in place and returns self)."""
        self.fields.append(field)
        return self

    def remove_field(self, name: str) -> bool:
        """Remove the first SchemaField matching `name`. Returns True if removed."""
        for idx, field in enumerate(self.fields):
            if field.name == name:
                del self.fields[idx]
                return True
        return False

    def get_field(self, name: str) -> SchemaField | None:
        """Return the first SchemaField matching `name`, or None."""
        for field in self.fields:
            if field.name == name:
                return field
        return None

    def to_langextract(self, *, include_output_schema: bool = True) -> LangExtractConfig:
        """Convert this schema to a google/langextract-ready configuration."""
        from doc_extraction.adapters.langextract_adapter import schema_to_langextract

        return schema_to_langextract(self, include_output_schema=include_output_schema)

    def to_json(self, path: str | Path | None = None, *, indent: int = 2) -> str:
        """Serialize this schema to a JSON Schema string, optionally writing to disk."""
        from doc_extraction.adapters.json_adapter import schema_to_json

        return schema_to_json(self, path=path, indent=indent)

    @classmethod
    def from_json(cls, source: str | Path | dict[str, Any]) -> ExtractionSchema:
        """Load an ExtractionSchema from a JSON file path, JSON string, or dict."""
        from doc_extraction.adapters.json_adapter import schema_from_json

        return schema_from_json(source)

    def to_csv(self, path: str | Path | None = None) -> str:
        """Serialize this schema's fields to CSV, optionally writing to disk."""
        from doc_extraction.adapters.csv_adapter import schema_to_csv

        return schema_to_csv(self, path=path)

    @classmethod
    def from_csv(cls, source: str | Path, *, name: str = "extracted_document") -> ExtractionSchema:
        """Load an ExtractionSchema from a CSV file path or CSV string."""
        from doc_extraction.adapters.csv_adapter import schema_from_csv

        return schema_from_csv(source, name=name)


class ExtractedItem(BaseModel):
    """Normalized representation of a single extracted entity/value from Stage 2."""

    field: str
    text: str
    attributes: dict[str, Any] = Field(default_factory=dict)
    char_start: int | None = None
    char_end: int | None = None
    grounded: bool = False


class ExtractionResult(BaseModel):
    """Open-ended Python result object returned by Stage 2 extraction."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    schema_name: str = ""
    items: list[ExtractedItem] = Field(default_factory=list)
    raw_document: Any = None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dictionary representation of extracted items."""
        from doc_extraction.adapters.result_adapter import result_to_dict

        return result_to_dict(self)

    def to_json(self, path: str | Path | None = None, *, indent: int = 2) -> str:
        """Serialize extracted items to JSON, optionally writing to disk."""
        from doc_extraction.adapters.result_adapter import result_to_json

        return result_to_json(self, path=path, indent=indent)

    def to_csv(self, path: str | Path | None = None) -> str:
        """Serialize extracted items to tabular CSV, optionally writing to disk."""
        from doc_extraction.adapters.result_adapter import result_to_csv

        return result_to_csv(self, path=path)
