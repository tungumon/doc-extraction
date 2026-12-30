# Tasks

## 1. Provider Capability Detection

- [x] 1.1 Implement `provider_supports_output_schema(model_id, provider=None)` in `src/doc_extraction/providers.py` using `langextract`'s provider router (`get_schema_class().from_output_schema`) with safe fallback, and verify Gemini (`True`), OpenAI (`True`), and Ollama (`False`) detection in `pytest tests/test_providers.py`.

## 2. Stage 1 Grounded Example Synthesis (`schema-discovery`)

- [x] 2.1 Add `generate_examples: bool | None = None` to `SchemaStrategy`, `SchemaGenerator`, `discover_schema`, and `DeterministicStrategy` (synthesizing verbatim grounded `SchemaExample`s from detected `Key: Value` and regex matches when enabled); verify with `pytest tests/test_discovery_deterministic.py tests/test_discovery_strategy.py`.
- [x] 2.2 Update `LLMStrategy` and `HybridStrategy` to auto-enable `generate_examples` when `generate_examples is None` and the resolved provider does not support `output_schema`, include `"examples"` in the prompt, filter out ungrounded extractions whose `text` is not a verbatim substring of `example.text`, and fall back to deterministic grounded examples in `HybridStrategy` if the LLM returns none; verify with `pytest tests/test_discovery_llm.py tests/test_discovery_hybrid.py`.

## 3. Stage 2 Provider-Aware Extraction & Docs (`document-extraction`)

- [x] 3.1 Update `Extractor` and `extract()` in `src/doc_extraction/extractor.py` to default `include_output_schema: bool | None = None` (auto-omitting `output_schema` for Ollama and other providers without `from_output_schema`, and raising a clear `ValueError` when `output_schema` is omitted and `examples` are empty); verify with `pytest tests/test_extractor.py`.
- [x] 3.2 Update `README.md` with a seamless Ollama Stage 1 -> Stage 2 example (no manual `examples` or `include_output_schema=False` needed) and verify end-to-end mocked Ollama workflow in `pytest tests/test_integration.py` plus full `pytest`.
