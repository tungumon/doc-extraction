"""Unit tests for provider_supports_output_schema capability detection (Task 1.1)."""

from doc_extraction.providers import provider_supports_output_schema


def test_gemini_and_openai_support_output_schema() -> None:
    assert provider_supports_output_schema("gemini-3.5-flash") is True
    assert provider_supports_output_schema("gemini-2.5-pro") is True
    assert provider_supports_output_schema("gpt-4o") is True
    assert provider_supports_output_schema("gpt-4o-mini") is True


def test_ollama_does_not_support_output_schema() -> None:
    assert provider_supports_output_schema("gemma2:2b") is False
    assert provider_supports_output_schema("llama3.2:3b") is False
    assert provider_supports_output_schema("custom-local", provider="ollama") is False


def test_unknown_model_falls_back_safely_to_true() -> None:
    assert provider_supports_output_schema("unregistered-custom-model-xyz") is True
    assert provider_supports_output_schema(None, None) is True
