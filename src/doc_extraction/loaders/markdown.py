"""Markdown document loader (.md, .markdown)."""

from __future__ import annotations

import re
from pathlib import Path

from doc_extraction.loaders.base import extract_key_values
from doc_extraction.models import Document, DocumentMetadata, EmptyDocumentError

_MD_HEADING_RE = re.compile(r"^\s*#{1,6}\s+(.+?)\s*#*\s*$")
_MD_TABLE_SEP_RE = re.compile(r"^\s*\|?(?:\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$")


def _extract_markdown_cues(text: str) -> tuple[list[str], list[list[str]]]:
    headings: list[str] = []
    table_headers: list[list[str]] = []
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        heading_match = _MD_HEADING_RE.match(line)
        if heading_match:
            headings.append(heading_match.group(1).strip())
            continue
        if idx > 0 and _MD_TABLE_SEP_RE.match(line) and "|" in lines[idx - 1]:
            raw_cells = [c.strip() for c in lines[idx - 1].strip().strip("|").split("|")]
            headers = [c for c in raw_cells if c]
            if headers:
                table_headers.append(headers)
    return headings, table_headers


class MarkdownLoader:
    """Loader for Markdown (.md, .markdown) files."""

    supported_extensions: tuple[str, ...] = (".md", ".markdown")

    def load(self, source: Path) -> Document:
        text = source.read_text(encoding="utf-8")
        if not text.strip():
            raise EmptyDocumentError(f"Markdown file '{source}' is empty.")
        headings, table_headers = _extract_markdown_cues(text)
        return Document(
            text=text,
            metadata=DocumentMetadata(
                source=str(source),
                format="markdown",
                headings=headings,
                key_values=extract_key_values(text),
                table_headers=table_headers,
            ),
        )
