# Proposal

## Why

`google/langextract` does not support `output_schema` on local Ollama models (and any provider whose schema class lacks `from_output_schema`), requiring few-shot `ExampleData` instead. Currently, `doc_extraction` passes `output_schema` by default in Stage 2 and does not synthesize few-shot examples in Stage 1, causing Ollama Stage 2 runs to fail unless the caller manually disables `output_schema` and authors `SchemaExample` objects by hand.

## What Changes

- Add grounded few-shot `SchemaExample` synthesis to Stage 1 (`DeterministicStrategy`, `LLMStrategy`, and `HybridStrategy`) controlled by `generate_examples: bool | None = None` (auto-enabled when the configured model/provider does not support `output_schema`, such as Ollama, or explicitly toggled via `True`/`False`).
- Add provider capability detection in Stage 2 (`Extractor` / `extract`) so `include_output_schema: bool | None = None` automatically omits `output_schema` for providers that do not support it (e.g., Ollama) while keeping `output_schema` enabled for providers that do (e.g., Gemini, OpenAI).
- Raise a clear, actionable `ValueError` in Stage 2 when a provider requires few-shot examples (no `output_schema` support) and the supplied `ExtractionSchema` has no `examples`.
- Update `README.md` with a seamless Ollama Stage 1 -> Stage 2 example.

## Capabilities

### New Capabilities
<!-- None — this change extends existing schema-discovery and document-extraction capabilities. -->

### Modified Capabilities
- `schema-discovery`: Add optional/auto-detected grounded `SchemaExample` generation across `deterministic`, `llm`, and `hybrid` strategies.
- `document-extraction`: Auto-detect provider `output_schema` support in Stage 2 (omitting `output_schema` for Ollama and similar providers) and validate that `examples` are present when `output_schema` is unavailable.

## Impact

- **Modified modules:** `src/doc_extraction/discovery/` (`base.py`, `deterministic.py`, `llm.py`, `hybrid.py`, `__init__.py`), `src/doc_extraction/extractor.py`, `README.md`.
- **New/updated tests:** `tests/test_discovery_deterministic.py`, `tests/test_discovery_llm.py`, `tests/test_discovery_hybrid.py`, `tests/test_extractor.py`, `tests/test_integration.py`.
- **Backwards compatibility:** Existing Gemini/OpenAI workflows remain unchanged (`include_output_schema=None` resolves to `True` for providers supporting `output_schema`, and explicit `include_output_schema=True/False` overrides still work).
