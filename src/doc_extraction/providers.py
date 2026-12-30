"""Provider capability inspection helpers built on google/langextract's router."""

from __future__ import annotations

from langextract import providers as lx_providers
from langextract.providers import router as lx_router


def provider_supports_output_schema(
    model_id: str | None = None,
    provider: str | None = None,
) -> bool:
    """Return True if the resolved google/langextract provider supports `output_schema`.

    Inspects `provider_cls.get_schema_class().from_output_schema` via `langextract`'s
    provider router. Falls back to `True` if the model/provider cannot be resolved
    (for example, when a custom or mocked model is used), except when `provider`
    explicitly names `"ollama"`.
    """
    if provider and provider.strip().lower() == "ollama":
        return False

    try:
        lx_providers.load_builtins_once()
        lx_providers.load_plugins_once()
        if provider:
            provider_cls = lx_router.resolve_provider(provider)
        elif model_id:
            provider_cls = lx_router.resolve(model_id)
        else:
            return True
    except Exception:
        return True

    get_schema_cls = getattr(provider_cls, "get_schema_class", None)
    if not callable(get_schema_cls):
        return False
    schema_cls = get_schema_cls()
    if schema_cls is None:
        return False
    return getattr(schema_cls, "from_output_schema", None) is not None
