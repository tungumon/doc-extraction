# Schema Adapters Specification

## Purpose
Provides a tool-agnostic, programmatically editable `ExtractionSchema` data model with `to_*` adapters for `google/langextract`, JSON Schema, and tabular CSV, as well as exporting to and loading from disk.

## ADDED Requirements

### Requirement: Tool-agnostic editable schema model
The library SHALL represent discovered or user-defined schemas as an `ExtractionSchema` Python object containing a document-level `name`/`description`, a `prompt_description`, a list of typed `SchemaField` definitions (name, type, description, required, optional enum/attributes), and optional few-shot examples, all editable programmatically in Python.

#### Scenario: Programmatically modify a discovered schema
- **WHEN** a caller receives an `ExtractionSchema` from Stage 1 and adds, removes, or renames a `SchemaField` in Python
- **THEN** all downstream adapters (`to_langextract()`, `to_json()`, `to_csv()`) immediately reflect the modified schema

### Requirement: LangExtract adapter (`to_langextract`)
`ExtractionSchema` SHALL provide a `to_langextract()` adapter method that produces a `langextract`-ready configuration object (containing `prompt_description`, `output_schema` compatible with `langextract`'s schema contract, and `examples` when present or requested).

#### Scenario: Convert schema to LangExtract inputs
- **WHEN** the caller invokes `schema.to_langextract()`
- **THEN** it returns a structured `LangExtractConfig` containing a non-empty `prompt_description`, a valid `langextract`-compatible `output_schema`, and any configured `ExampleData` instances ready to pass into `lx.extract(...)`

### Requirement: JSON adapter (`to_json`) and disk export/import
`ExtractionSchema` SHALL provide a `to_json(path=None)` method that renders the schema as a standard JSON Schema dictionary/string, optionally writing it to disk when `path` is provided, and a `from_json(source)` constructor to reload a saved schema from a JSON string, dict, or file path.

#### Scenario: Export schema to JSON on disk and reload
- **WHEN** the caller calls `schema.to_json(path="schema.json")` and later calls `ExtractionSchema.from_json("schema.json")`
- **THEN** the file `schema.json` is written as valid JSON and `from_json` reconstructs an equivalent `ExtractionSchema`

#### Scenario: Convert schema to in-memory JSON without writing to disk
- **WHEN** the caller calls `schema.to_json()` with no `path`
- **THEN** it returns the JSON string representation in memory without creating any files

### Requirement: Tabular CSV adapter (`to_csv`) and disk export/import
`ExtractionSchema` SHALL provide a `to_csv(path=None)` method that renders the schema's fields as tabular CSV rows (columns: field name, type, description, required, enum/allowed values), optionally writing the CSV to disk when `path` is provided, and a `from_csv(source)` constructor to reload a schema from CSV.

#### Scenario: Export schema to CSV on disk and reload
- **WHEN** the caller calls `schema.to_csv(path="schema.csv")` and later calls `ExtractionSchema.from_csv("schema.csv")`
- **THEN** `schema.csv` contains a header row and one row per `SchemaField`, and `from_csv` reconstructs an equivalent `ExtractionSchema`

#### Scenario: Convert schema to in-memory CSV string
- **WHEN** the caller calls `schema.to_csv()` with no `path`
- **THEN** it returns the CSV-formatted string in memory without creating any files
