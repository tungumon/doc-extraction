# Tasks

## 1. Project Scaffolding & Core Models

- [x] 1.1 Create `pyproject.toml` (library-only, no `[project.scripts]` CLI entry points) and `src/doc_extraction/` package layout with dependencies (`langextract`, `pydantic`, `pypdf`, `python-docx`, `beautifulsoup4`, `pytest`); verify editable install (`pip install -e ".[dev]"`) succeeds and `pyproject.toml` defines no CLI scripts.
- [x] 1.2 Implement core data models in `src/doc_extraction/models.py` (`Document`, `DocumentMetadata`, `SchemaField`, `SchemaExample`, `ExtractionSchema`, `LangExtractConfig`, `ExtractedItem`, `ExtractionResult`, and typed exceptions `UnsupportedDocumentFormatError`, `EmptyDocumentError`) and verify with unit tests in `tests/test_models.py` (`pytest tests/test_models.py`).

## 2. Document Ingestion (`document-ingestion`)

- [x] 2.1 Implement the `DocumentLoader` protocol and plain text / Markdown loaders (`src/doc_extraction/loaders/text.py`, `markdown.py`) with raw string support and heading/key-value structural cue extraction; verify with `pytest tests/test_loaders_text.py`.
- [x] 2.2 Implement PDF, DOCX, and HTML loaders (`src/doc_extraction/loaders/pdf.py`, `docx.py`, `html.py`) extracting normalized text plus heading/table cues and raising `EmptyDocumentError` on empty/unreadable content; verify with fixture-based unit tests in `tests/test_loaders_formats.py`.
- [x] 2.3 Implement the unified `load_document(source)` dispatcher (`src/doc_extraction/loaders/__init__.py`) handling raw strings, supported extensions, `FileNotFoundError`, and `UnsupportedDocumentFormatError`; verify with `pytest tests/test_loaders_dispatch.py`.

## 3. Schema Adapters & Persistence (`schema-adapters`)

- [x] 3.1 Implement `ExtractionSchema.to_json(path=None)` and `ExtractionSchema.from_json(source)` supporting in-memory JSON Schema serialization, disk export, and lossless round-trip reloading; verify with `pytest tests/test_schema_json_adapter.py`.
- [x] 3.2 Implement `ExtractionSchema.to_csv(path=None)` and `ExtractionSchema.from_csv(source)` supporting tabular CSV serialization, disk export, and round-trip reloading; verify with `pytest tests/test_schema_csv_adapter.py`.
- [x] 3.3 Implement `ExtractionSchema.to_langextract()` producing a valid `LangExtractConfig` (`prompt_description`, `output_schema`, and `langextract.data.ExampleData` list) and verifying programmatic edits to `ExtractionSchema` propagate to all adapters; verify with `pytest tests/test_schema_langextract_adapter.py`.

## 4. Stage 1: Schema Discovery (`schema-discovery`)

- [ ] 4.1 Implement the `SchemaStrategy` interface, `StrategyType` (`deterministic`, `llm`, `hybrid`), and `SchemaGenerator` / `discover_schema(document, *, strategy, ...)` enforcing explicit strategy selection (raising on missing/invalid strategy); verify with `pytest tests/test_discovery_strategy.py`.
- [ ] 4.2 Implement `DeterministicStrategy` (`src/doc_extraction/discovery/deterministic.py`) using zero-LLM heuristics (structural cues, `Key: Value` patterns, regex entity detection, keyword extraction) and verify offline execution with no API keys in `pytest tests/test_discovery_deterministic.py`.
- [ ] 4.3 Implement `LLMStrategy` (`src/doc_extraction/discovery/llm.py`) using `langextract`'s model/provider ecosystem with long-document sampling and optional caller `instructions`/`max_fields`; verify with mocked LLM unit tests in `tests/test_discovery_llm.py`.
- [ ] 4.4 Implement `HybridStrategy` (`src/doc_extraction/discovery/hybrid.py`) running `DeterministicStrategy` first and passing its structural cues and candidates into `LLMStrategy` for refinement; verify with mocked LLM unit tests in `tests/test_discovery_hybrid.py`.

## 5. Stage 2: Decoupled Extraction (`document-extraction`)

- [ ] 5.1 Implement `Extractor` and `extract(document, schema, ...)` in `src/doc_extraction/extractor.py` delegating to `langextract.extract`, supporting Stage 1 bypass with custom or disk-loaded schemas, preserving source grounding (`char_interval`), and passing through `langextract` provider options; verify with mocked `langextract` tests in `tests/test_extractor.py`.
- [ ] 5.2 Implement `ExtractionResult` serialization helpers (`to_dict()`, `to_json(path=None)`, `to_csv(path=None)`) for in-memory inspection and disk export; verify with `pytest tests/test_result_adapters.py`.
- [ ] 5.3 Export the public library API in `src/doc_extraction/__init__.py` and document library usage examples (Stage 1 -> edit -> Stage 2, Stage 1 bypass, JSON/CSV disk export) in `README.md`; verify imports and documented snippets with `pytest tests/test_public_api.py`.

## 6. End-to-End Integration & Validation

- [ ] 6.1 Add cross-stage integration tests (`tests/test_integration.py`) covering multi-format document ingestion -> Stage 1 (`deterministic`, mocked `llm`, mocked `hybrid`) -> programmatic schema edit & disk round-trip -> Stage 2 mocked `langextract` extraction -> JSON/CSV export, and verify the full suite passes (`pytest`).
