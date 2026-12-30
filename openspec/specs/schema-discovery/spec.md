# Schema Discovery Specification

## Purpose
Analyzes a single unstructured document independently to automatically infer a per-document `ExtractionSchema` using an explicitly selected strategy (`deterministic`, `llm`, or `hybrid`).

## Requirements

### Requirement: Explicit strategy selection
The Stage 1 schema generator SHALL implement a Strategy pattern supporting `deterministic`, `llm`, and `hybrid` strategies, and MUST require the caller to explicitly specify which strategy to use with no silent default.

#### Scenario: Missing strategy raises error
- **WHEN** the caller invokes schema discovery without specifying a `strategy`
- **THEN** the library raises a `TypeError` or `ValueError` indicating that `strategy` is required and must be one of `deterministic`, `llm`, or `hybrid`

#### Scenario: Invalid strategy value raises error
- **WHEN** the caller passes an unrecognized strategy identifier (e.g., `"auto"`)
- **THEN** the library raises a `ValueError` listing the valid strategies

### Requirement: Per-document independent schema generation
Each invocation of schema discovery SHALL analyze the provided document independently and return a dedicated `ExtractionSchema` tailored to that document's content.

#### Scenario: Two different documents produce independent schemas
- **WHEN** the caller runs schema discovery on an invoice document and separately on a medical note
- **THEN** each call returns an independent `ExtractionSchema` reflecting only the fields/entities relevant to its respective document

### Requirement: Deterministic strategy
When `strategy="deterministic"` is selected, the generator SHALL infer candidate extraction fields and keywords using zero-LLM heuristics (structural cues, `Key: Value` patterns, regex entity detectors such as dates/emails/currencies/URLs, and statistical keyword extraction) and MUST NOT make any external LLM calls.

#### Scenario: Offline deterministic schema discovery
- **WHEN** the caller runs schema discovery with `strategy="deterministic"` on a document containing headings, `Key: Value` lines, dates, and monetary amounts without any LLM API key configured
- **THEN** the generator returns a valid `ExtractionSchema` without invoking any LLM provider

### Requirement: LLM strategy
When `strategy="llm"` is selected, the generator SHALL use a configured LLM (via `langextract`'s supported provider ecosystem such as Gemini, OpenAI, or Ollama) to inspect the document and produce a semantic `ExtractionSchema` including field names, types, descriptions, and an extraction prompt description.

#### Scenario: LLM schema discovery on unstructured prose
- **WHEN** the caller runs schema discovery with `strategy="llm"` and a valid model configuration on an unstructured narrative document
- **THEN** the generator returns a validated `ExtractionSchema` containing semantically named fields, types, descriptions, and a `prompt_description`

#### Scenario: Long document sampling for LLM discovery
- **WHEN** the input document exceeds the configured character budget for Stage 1 schema discovery
- **THEN** the LLM strategy samples representative excerpts (e.g., beginning, middle, and end chunks) so schema generation succeeds without exceeding context limits

### Requirement: Hybrid strategy
When `strategy="hybrid"` is selected, the generator SHALL run the deterministic heuristic analyzer first to collect structural cues and candidate fields, and then pass those candidates along with the document (or sampled excerpts) to the LLM to refine, deduplicate, and enrich into the final `ExtractionSchema`.

#### Scenario: Hybrid strategy refines deterministic candidates
- **WHEN** the caller runs schema discovery with `strategy="hybrid"` on a semi-structured document
- **THEN** deterministic cues are passed as context to the LLM stage and the resulting `ExtractionSchema` reflects refined, deduplicated fields with semantic descriptions

### Requirement: Optional caller guidance
The schema generator SHALL accept optional caller instructions (e.g., `instructions` or `max_fields`) to steer what kinds of keywords and entities Stage 1 prioritizes.

#### Scenario: Caller provides domain hint
- **WHEN** the caller passes `instructions="Focus on contract parties, effective dates, and payment terms"` to `llm` or `hybrid` schema discovery
- **THEN** the prompt sent to the LLM incorporates the caller's guidance when generating the `ExtractionSchema`

### Requirement: Grounded few-shot example synthesis
Stage 1 schema discovery SHALL support a `generate_examples: bool | None = None` option across `deterministic`, `llm`, and `hybrid` strategies that synthesizes grounded `SchemaExample` entries whose `extraction.text` values appear verbatim in each example's `text`.

#### Scenario: Auto-enable example synthesis for providers without output_schema support
- **WHEN** the caller runs `discover_schema` with `generate_examples=None` and an Ollama `model_id` (or another provider whose `langextract` schema class does not support `output_schema`)
- **THEN** Stage 1 automatically enables few-shot example synthesis and populates `schema.examples` with grounded `SchemaExample` entries

#### Scenario: Explicitly request grounded examples in deterministic strategy
- **WHEN** the caller runs `discover_schema(doc, strategy="deterministic", generate_examples=True)` on a document with `Key: Value` pairs or regex-matched entities
- **THEN** `DeterministicStrategy` returns an `ExtractionSchema` containing at least one grounded `SchemaExample` whose extractions match verbatim substrings of the example text without making any LLM calls

#### Scenario: Ungrounded LLM-generated example extractions are filtered out
- **WHEN** the LLM returns a `SchemaExample` containing an extraction whose `text` does not appear verbatim in `example.text`
- **THEN** Stage 1 drops the ungrounded extraction (and omits empty examples) so `langextract` receives only aligned examples

