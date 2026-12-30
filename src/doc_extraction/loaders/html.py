"""HTML document loader (.html, .htm) using BeautifulSoup."""

from __future__ import annotations

from pathlib import Path

from bs4 import BeautifulSoup

from doc_extraction.loaders.base import extract_key_values
from doc_extraction.models import Document, DocumentMetadata, EmptyDocumentError


class HTMLLoader:
    """Loader for HTML (.html, .htm) documents."""

    supported_extensions: tuple[str, ...] = (".html", ".htm")

    def load(self, source: Path) -> Document:
        raw_html = source.read_text(encoding="utf-8")
        soup = BeautifulSoup(raw_html, "html.parser")

        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()

        headings = [
            h.get_text(" ", strip=True)
            for h in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
            if h.get_text(" ", strip=True)
        ]

        table_headers: list[list[str]] = []
        for table in soup.find_all("table"):
            ths = [th.get_text(" ", strip=True) for th in table.find_all("th")]
            ths = [h for h in ths if h]
            if ths:
                table_headers.append(ths)

        lines = [line.strip() for line in soup.get_text("\n").splitlines()]
        text = "\n".join(line for line in lines if line).strip()
        if not text:
            raise EmptyDocumentError(f"HTML file '{source}' contains no visible text.")

        return Document(
            text=text,
            metadata=DocumentMetadata(
                source=str(source),
                format="html",
                headings=headings,
                key_values=extract_key_values(text),
                table_headers=table_headers,
            ),
        )
