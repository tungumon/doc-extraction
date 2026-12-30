# Spec Delta

## ADDED Requirements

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
