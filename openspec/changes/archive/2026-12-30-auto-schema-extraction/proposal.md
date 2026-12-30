# Proposal

## Why

`google/langextract` extracts source-grounded structured spans from plain text, but requires callers to manually author extraction prompts, schemas, and few-shot examples up front—and does not parse common document formats such as PDF or DOCX. This project introduces a Python library on top of `google/langextract` that adds a decoupled preceding stage to automatically inspect any unstructured document and generate an editable, tool-agnostic extraction schema ready to feed into `langextract` or export to JSON/CSV.

## What Changes

- Introduce a Python library API (no CLI) layered on top of `google/langextract`.
- Add built-in document ingestion supporting PDF, DOCX, HTML, Markdown, and plain text (as file paths or raw strings) into a normalized document representation with structural cues.
- Add a decoupled Stage 1 (`SchemaGenerator`) using a Strategy pattern (`deterministic`, `llm`, and `hybrid`) where the caller MUST explicitly select the strategy to generate a per-document extraction schema.
- Introduce a tool-agnostic, programmatically editable `ExtractionSchema` model with `to_langextract()`, `to_json()`, and `to_csv()` adapters, plus export-to-disk and load-from-disk support.
- Add a decoupled Stage 2 (`Extractor`) wrapping `google/langextract` that accepts any `ExtractionSchema` (allowing callers to modify a Stage 1 schema or skip Stage 1 entirely) and returns a structured Python `ExtractionResult` object (with JSON, CSV, and disk export helpers) while leaving downstream persistence (e.g., relational databases) open to the caller.

## Capabilities

### New Capabilities
- `document-ingestion`: Load unstructured documents from raw strings or files (PDF, DOCX, HTML, Markdown, plain text) into a normalized text and structural-metadata representation.
- `schema-discovery`: Per-document automated extraction schema discovery via an explicitly selected strategy (`deterministic`, `llm`, or `hybrid`) with optional caller guidance.
- `schema-adapters`: Tool-agnostic `ExtractionSchema` representation supporting programmatic editing, disk persistence/loading, and conversion via `to_langextract()`, `to_json()`, and `to_csv()`.
- `document-extraction`: Decoupled `google/langextract`-backed extraction stage accepting any `ExtractionSchema` (supporting Stage 1 bypass) and returning a Python result object with JSON, CSV, and disk export helpers.

### Modified Capabilities
<!-- None — greenfield repository with no existing specs. -->

## Impact

- **New Python package** (`pyproject.toml`, `src/doc_extraction/`, `tests/`) exposing a library-only API (no CLI entry points).
- **Dependencies:** `langextract`, document parsers for PDF (`pypdf` or `pymupdf`), DOCX (`python-docx`), HTML (`beautifulsoup4`), and schema modeling (`pydantic`).
- **LLM providers:** Reuses `google/langextract`'s provider ecosystem (Gemini, OpenAI, Ollama) for `llm`/`hybrid` schema discovery and Stage 2 extraction.
