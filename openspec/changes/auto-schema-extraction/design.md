# Design

## Context

See `proposal.md` for motivation and scope. This is a greenfield Python library (`doc_extraction`) built on top of `google/langextract` (Python 3.10+, Pydantic v2). `langextract` expects plain text plus an extraction specification (`prompt_description`, `examples`, and optionally `output_schema` for Gemini/OpenAI) and returns an `AnnotatedDocument` of grounded `Extraction` spans. This library adds built-in multi-format ingestion and a decoupled, strategy-driven Stage 1 that generates an editable, tool-agnostic `ExtractionSchema` with adapters for `langextract`, JSON, and CSV.

## Goals / Non-Goals

**Goals:**
- Provide a clean, Pythonic, library-only API with no CLI surface.
- Decouple ingestion (`load_document`), Stage 1 (`discover_schema` / `SchemaGenerator`), and Stage 2 (`extract` / `Extractor`) so callers can inspect/modify schemas between stages or skip Stage 1 completely.
- Enforce explicit strategy selection (`deterministic`, `llm`, `hybrid`) in Stage 1 via a Strategy pattern.
- Keep `ExtractionSchema` tool-agnostic and round-trippable to/from disk (JSON and CSV) while offering a first-class `to_langextract()` adapter.
- Reuse `google/langextract`'s LLM provider/model configuration (Gemini, OpenAI, Ollama) across Stage 1 (`llm`/`hybrid`) and Stage 2.

**Non-Goals:**
- No CLI scripts, web UI, or REST server.
- No built-in relational database connectors, ORM models, or persistent schema registry (callers receive Python objects/exports and handle downstream persistence).
- No OCR for scanned image-only PDFs in v1 (text-based PDFs are supported out of the box; scanned/OCR support can be added later via the loader interface).

## Decisions

### 1. Package Layout (`src/doc_extraction/`)
Organize the library into focused modules matching the four capabilities:
- `doc_extraction/models.py`: `Document`, `DocumentMetadata`, `SchemaField`, `ExtractionSchema`, `LangExtractConfig`, `ExtractionResult`.
- `doc_extraction/loaders/`: `DocumentLoader` protocol + built-in loaders (`pdf.py`, `docx.py`, `html.py`, `markdown.py`, `text.py`) and a unified `load_document(source)` dispatcher.
- `doc_extraction/discovery/`: Strategy pattern (`SchemaStrategy` protocol) with `DeterministicStrategy`, `LLMStrategy`, `HybridStrategy`, and `SchemaGenerator` / `discover_schema(...)`.
- `doc_extraction/adapters/`: Adapter helpers wired onto `ExtractionSchema` and `ExtractionResult` (`to_langextract`, `to_json`, `from_json`, `to_csv`, `from_csv`).
- `doc_extraction/extractor.py`: `Extractor` / `extract(document, schema, ...)` wrapping `langextract.extract(...)`.

*Alternative considered:* Putting schema generation and extraction in a single monolithic `Pipeline` class. Rejected because callers explicitly need Stage 1 and Stage 2 decoupled so schemas can be edited, saved, or supplied directly without invoking Stage 1.

### 2. Document Parsing Dependencies (Out-of-the-Box)
- **PDF:** `pypdf` (pure Python, lightweight, reliable text extraction from standard PDFs).
- **DOCX:** `python-docx` (extracts paragraphs, heading styles, and tables cleanly).
- **HTML:** `beautifulsoup4` (strips `<script>`/`<style>`, extracts clean text plus `<h1>`–`<h6>` and `<th>` cues).
- **Markdown & Plain Text:** Standard library (`re` / UTF-8 file reading) to extract Markdown headings (`# ...`) and key-value lines without heavy dependencies.

*Alternative considered:* Heavyweight parsers like `unstructured` or `docling`. Rejected for v1 to keep installation fast and dependency footprints manageable; the `DocumentLoader` protocol allows callers to swap in custom loaders if needed.

### 3. Stage 1 Strategy Pattern & Explicit Selection
- Define a `SchemaStrategy` ABC/Protocol with `generate(document: Document, *, instructions: str | None = None, max_fields: int | None = None) -> ExtractionSchema`.
- Expose a `StrategyType` enum / literal (`"deterministic" | "llm" | "hybrid"`) and require `strategy` as a mandatory parameter (no default value) on `discover_schema()` and `SchemaGenerator`.
- **DeterministicStrategy:** Pure Python heuristics—extracts `Key: Value` patterns, document headings/table headers from `DocumentMetadata`, typed regex entities (dates, emails, URLs, currencies, percentages, IDs), and frequency-based keyword terms, producing an `ExtractionSchema` with zero network calls.
- **LLMStrategy:** Samples representative excerpts when `len(document.text) > max_sample_chars` (head + middle + tail) and prompts the configured LLM (using `langextract`'s model factory/providers so Gemini, OpenAI, and Ollama work consistently) to return structured JSON validated directly into `ExtractionSchema`.
- **HybridStrategy:** Runs `DeterministicStrategy` first, serializes its structural cues and candidate fields as grounding context, and invokes `LLMStrategy` to merge, deduplicate, rename, and enrich them into a clean final `ExtractionSchema`.

*Alternative considered:* Defaulting to `hybrid` when omitted. Rejected per user requirement that the caller must always explicitly choose the strategy.

### 4. Tool-Agnostic `ExtractionSchema` & Adapters
- `ExtractionSchema` is a Pydantic `BaseModel` containing `name`, `description`, `prompt_description`, `fields: list[SchemaField]`, and `examples: list[SchemaExample]` (tool-agnostic mirror of `ExampleData`).
- `to_langextract()` builds a `LangExtractConfig` containing:
  - `prompt_description`: generated from `schema.prompt_description` + field descriptions.
  - `output_schema`: a `langextract`-compatible output-envelope JSON Schema built from `schema.fields` (usable with Gemini/OpenAI structured output).
  - `examples`: `list[lx.data.ExampleData]` converted from `schema.examples` (required by providers like Ollama that do not support `output_schema`).
- `to_json(path=None)` renders standard JSON Schema (embedding `x-doc-extraction` metadata such as `prompt_description` and `examples` so `from_json()` round-trips losslessly).
- `to_csv(path=None)` renders a flat field table (`name,type,description,required,enum`) using Python's `csv` module, with `from_csv()` reconstructing the `ExtractionSchema`.

### 5. Stage 2 `langextract` Integration & Result Shape
- `extract(document, schema, *, model_id=..., **langextract_kwargs)` accepts either a `Document`, `Path`, or `str` and an `ExtractionSchema` (or `LangExtractConfig`), calls `schema.to_langextract()`, and delegates to `lx.extract(...)`.
- Wraps the returned `AnnotatedDocument` in `ExtractionResult`, preserving:
  - `raw_document`: the original `langextract` `AnnotatedDocument`.
  - `items`: normalized list of grounded extracted items (`field`, `text`, `attributes`, `char_start`, `char_end`, `grounded`).
  - `to_dict()`, `to_json(path=None)`, and `to_csv(path=None)` so callers can either work with Python variables directly or export to disk.

## Risks / Trade-offs

- **Ollama / providers without `output_schema` support:** `langextract`'s Ollama provider uses JSON mode with few-shot `examples` rather than `output_schema`. -> Mitigation: `to_langextract()` supports generating/passing `examples`, and `LLMStrategy`/`HybridStrategy` can optionally synthesize grounded few-shot examples from the document text when requested.
- **Scanned (image-only) PDFs:** `pypdf` cannot extract text from image-only PDFs. -> Mitigation: Detect empty extracted text on PDFs and raise a clear `EmptyDocumentError` noting that OCR preprocessing is required for scanned PDFs.
- **Deterministic schema quality on pure prose:** Heuristic extraction on narrative prose without headings or `Key: Value` patterns yields coarser keyword/entity fields than an LLM. -> Mitigation: Document this clearly and encourage `hybrid` or `llm` for unstructured prose, while keeping `deterministic` fast and predictable for semi-structured docs.
- **Schema drift across documents:** Because each document gets its own independent schema, two similar documents may yield differently named fields if Stage 1 is run separately on each. -> Mitigation: Callers who want a consistent schema across multiple documents can run Stage 1 once, optionally edit/save the `ExtractionSchema` (`to_json`/`to_csv`), and reuse it across subsequent documents by skipping Stage 1.
