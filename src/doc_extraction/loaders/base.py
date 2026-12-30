"""Base protocol and shared structural-cue helpers for document loaders."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Protocol, runtime_checkable

from doc_extraction.models import Document

_KV_LINE_RE = re.compile(
    r"^\s*(?:[-*]\s+)?([A-Za-z][A-Za-z0-9 _/\-#]{1,45}?)\s*:\s+(.+?)\s*$"
)
_URL_PREFIX_RE = re.compile(r"^https?$", re.IGNORECASE)


@runtime_checkable
class DocumentLoader(Protocol):
    """Protocol implemented by all format-specific document loaders."""

    supported_extensions: tuple[str, ...]

    def load(self, source: Path) -> Document:
        """Load a document from a local file path."""
        ...


def extract_key_values(text: str) -> dict[str, str]:
    """Extract clean `Key: Value` pairs from text lines as structural cues."""
    key_values: dict[str, str] = {}
    for line in text.splitlines():
        match = _KV_LINE_RE.match(line)
        if not match:
            continue
        key, value = match.group(1).strip(), match.group(2).strip()
        if _URL_PREFIX_RE.match(key):
            continue
        if value.startswith("//"):
            continue
        if len(key.split()) > 6:
            continue
        if key not in key_values:
            key_values[key] = value
    return key_values
