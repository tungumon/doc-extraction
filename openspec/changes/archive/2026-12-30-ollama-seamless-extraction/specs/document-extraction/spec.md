# Spec Delta

## ADDED Requirements

### Requirement: Provider-aware output_schema negotiation
Stage 2 (`Extractor` and `extract`) SHALL default `include_output_schema` to `None` (auto-detect) and inspect the resolved `google/langextract` provider's schema capability so `output_schema` is passed for providers that support it (such as Gemini and OpenAI) and automatically omitted for providers that do not (such as Ollama).

#### Scenario: Auto-omit output_schema for Ollama models
- **WHEN** the caller invokes `extract(doc, schema, model_id="gemma2:2b")` with a schema containing grounded `examples` and `include_output_schema=None`
- **THEN** Stage 2 omits `output_schema` from the `lx.extract(...)` call and passes `examples` instead

#### Scenario: Auto-include output_schema for Gemini and OpenAI models
- **WHEN** the caller invokes `extract(doc, schema, model_id="gemini-3.5-flash")` with `include_output_schema=None`
- **THEN** Stage 2 passes `output_schema` to `lx.extract(...)`

#### Scenario: Clear error when provider requires examples but schema has none
- **WHEN** the caller invokes `extract(doc, schema, model_id="gemma2:2b")` (or explicitly passes `include_output_schema=False`) with a schema whose `examples` list is empty
- **THEN** Stage 2 raises a `ValueError` explaining that the selected model/provider requires at least one `SchemaExample` and suggesting `generate_examples=True` in Stage 1 or attaching `SchemaExample` entries manually
