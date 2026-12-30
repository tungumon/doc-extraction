# Design

## Context

See `proposal.md` for motivation. In `google/langextract` 1.7.3:
- `GeminiLanguageModel.get_schema_class()` (`GeminiSchema`) and `OpenAILanguageModel.get_schema_class()` (`OpenAISchema`) implement `from_output_schema`, so `lx.extract(..., output_schema=...)` works without few-shot `examples`.
- `OllamaLanguageModel.get_schema_class()` (`FormatModeSchema`) does **not** implement `from_output_schema`; passing `output_schema` raises `unsupported_output_schema_error`, and omitting `output_schema` requires at least one `ExampleData` in `examples`.

## Goals / Non-Goals

**Goals:**
- Detect `output_schema` support dynamically via `langextract`'s own provider router rather than hardcoding model name lists.
- Synthesize grounded `SchemaExample` objects in Stage 1 across all three strategies (`deterministic`, `llm`, `hybrid`), auto-enabled when the target provider does not support `output_schema`.
- Make Stage 2 (`Extractor` / `extract`) work seamlessly with Ollama out of the box when fed a Stage 1 schema (or a custom schema with `examples`), and fail fast with an actionable error if `examples` are missing.

**Non-Goals:**
- Synthesizing fake/hallucinated examples in Stage 2 when the caller skips Stage 1 with an example-less schema on Ollama (better to fail fast with a clear error than inject low-quality synthetic text).
- Changing `ExtractionSchema` serialization formats (`to_json` already round-trips `examples` losslessly).

## Decisions

### 1. Dynamic Provider Capability Helper (`provider_supports_output_schema`)
Add a small shared helper `provider_supports_output_schema(model_id: str | None, provider: str | None = None) -> bool` (e.g., in `doc_extraction/providers.py` or `extractor.py`) that uses `langextract.factory._resolve_provider_class(ModelConfig(model_id=model_id, provider=provider))` (with safe fallback to `True` if resolution fails on a custom/mocked model) and checks `getattr(provider_cls.get_schema_class(), "from_output_schema", None) is not None`.

*Alternative considered:* Hardcoding regexes like `"gemma|llama|mistral|qwen"` to detect Ollama. Rejected because `langextract` already maintains its own provider registry and custom/community providers may also lack `from_output_schema`.

### 2. Grounded Example Synthesis in Stage 1
- Add `generate_examples: bool | None = None` to `SchemaStrategy.generate`, `SchemaGenerator.__init__` / `.generate`, and `discover_schema`.
- When `generate_examples is None`:
  - `DeterministicStrategy`: defaults to `False` (zero extra noise unless requested via `generate_examples=True`).
  - `LLMStrategy` and `HybridStrategy`: resolves to `not provider_supports_output_schema(model_id, provider)` so Ollama automatically gets grounded examples while Gemini/OpenAI keep lean prompts unless `generate_examples=True`.
- **Deterministic example synthesis:** Build a `SchemaExample` from a short grounded excerpt of `document.text` (matching lines containing detected `Key: Value` values or regex matches), verifying each `extraction.text` is a verbatim substring of `example.text` and ordering extractions by appearance.
- **LLM / Hybrid example synthesis:** When `generate_examples` is True, extend the discovery prompt JSON template with an `"examples"` array requesting 1–2 short verbatim excerpts from the document with exact `extraction.text` substrings, then filter out any extraction whose `text` does not appear in `example.text` (and drop examples with zero remaining grounded extractions).

### 3. Stage 2 Auto-Negotiation (`include_output_schema: bool | None = None`)
- Change `Extractor(..., include_output_schema: bool | None = None)` and `extract(..., include_output_schema: bool | None = None)`.
- When `None`, resolve `use_output_schema = provider_supports_output_schema(effective_model_id, effective_provider)`.
- When `use_output_schema` is `False` and `lx_config.examples` is empty (and caller did not pass `examples` in `langextract_kwargs`), raise `ValueError` with a clear message pointing to `generate_examples=True` or `SchemaExample`.

## Risks / Trade-offs

- **Using `langextract.factory._resolve_provider_class` (private helper):** Could shift in future `langextract` releases. -> Mitigation: Encapsulate inside a single helper function with `try/except` fallback using `langextract.providers.router.resolve` so any upstream rename degrades gracefully.
- **Small local Ollama models generating ungrounded example text:** Smaller models occasionally paraphrase `extraction.text`. -> Mitigation: Filter out ungrounded extractions post-parse, and in `HybridStrategy` fall back to `DeterministicStrategy`'s grounded example if the LLM returns zero grounded examples.
