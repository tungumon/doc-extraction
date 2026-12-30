"""Zero-LLM heuristic schema discovery strategy."""

from __future__ import annotations

import re
from collections import Counter

from doc_extraction.discovery.base import filter_grounded_examples
from doc_extraction.models import (
    Document,
    ExtractionSchema,
    FieldType,
    SchemaExample,
    SchemaExampleExtraction,
    SchemaField,
)

_DATE_RE = re.compile(
    r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}|"
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})\b",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_URL_RE = re.compile(r"\bhttps?://[^\s<>\"']+\b", re.IGNORECASE)
_CURRENCY_RE = re.compile(r"(?:[$€£¥]\s?\d[\d,]*(?:\.\d{1,2})?|\b\d[\d,]*(?:\.\d{1,2})?\s?(?:USD|EUR|GBP)\b)")
_PERCENT_RE = re.compile(r"\b\d+(?:\.\d+)?%")
_INT_RE = re.compile(r"^-?\d+$")
_NUM_RE = re.compile(r"^-?\d[\d,]*\.\d+$")
_BOOL_RE = re.compile(r"^(?:true|false|yes|no)$", re.IGNORECASE)
_WORD_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9_-]{3,}\b")

_STOPWORDS = frozenset(
    {
        "about", "above", "after", "again", "against", "also", "been", "before",
        "being", "between", "both", "could", "does", "doing", "down", "during",
        "each", "from", "further", "have", "having", "here", "hers", "herself",
        "himself", "into", "itself", "just", "more", "most", "myself", "once",
        "only", "other", "ours", "ourselves", "over", "same", "should", "some",
        "such", "than", "that", "their", "theirs", "them", "themselves", "then",
        "there", "these", "they", "this", "those", "through", "under", "until",
        "very", "were", "what", "when", "where", "which", "while", "with", "would",
        "your", "yours", "yourself", "will", "shall", "must",
    }
)


def _slugify(label: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", label.strip().lower()).strip("_")
    return slug or "field"


def _infer_value_type(value: str) -> FieldType:
    val = value.strip()
    if _DATE_RE.fullmatch(val):
        return "date"
    if _BOOL_RE.fullmatch(val):
        return "boolean"
    if _INT_RE.fullmatch(val):
        return "integer"
    if _NUM_RE.fullmatch(val) or _CURRENCY_RE.fullmatch(val) or _PERCENT_RE.fullmatch(val):
        return "number"
    return "string"


def _synthesize_deterministic_examples(
    document: Document,
    fields: list[SchemaField],
    max_excerpt_chars: int = 600,
) -> list[SchemaExample]:
    """Build a grounded SchemaExample directly from verbatim document matches."""
    excerpt = document.text[:max_excerpt_chars].strip()
    if not excerpt:
        return []

    field_names = {f.name for f in fields}
    extractions: list[SchemaExampleExtraction] = []
    used_spans: set[tuple[str, str]] = set()

    def _add_extraction(field_name: str, matched_text: str) -> None:
        if field_name not in field_names or not matched_text:
            return
        if matched_text not in excerpt:
            return
        key = (field_name, matched_text)
        if key in used_spans:
            return
        used_spans.add(key)
        extractions.append(SchemaExampleExtraction(field=field_name, text=matched_text))

    # 1. Key-value matches appearing in the excerpt
    for raw_key, raw_val in document.metadata.key_values.items():
        _add_extraction(_slugify(raw_key), raw_val)

    # 2. Regex entity matches appearing in the excerpt
    regex_targets = (
        ("date", _DATE_RE),
        ("email", _EMAIL_RE),
        ("url", _URL_RE),
        ("monetary_amount", _CURRENCY_RE),
        ("percentage", _PERCENT_RE),
    )
    for field_name, pattern in regex_targets:
        match = pattern.search(excerpt)
        if match:
            _add_extraction(field_name, match.group(0))

    return filter_grounded_examples([SchemaExample(text=excerpt, extractions=extractions)])


class DeterministicStrategy:
    """Zero-LLM heuristic strategy using structural cues, regexes, and keywords."""

    def generate(
        self,
        document: Document,
        *,
        instructions: str | None = None,
        max_fields: int | None = None,
        generate_examples: bool | None = None,
    ) -> ExtractionSchema:
        fields: list[SchemaField] = []
        seen: set[str] = set()

        def _add(
            raw_name: str,
            field_type: FieldType,
            description: str,
            required: bool = False,
        ) -> None:
            name = _slugify(raw_name)
            if name in seen:
                return
            seen.add(name)
            fields.append(
                SchemaField(
                    name=name,
                    type=field_type,
                    description=description,
                    required=required,
                )
            )

        # 1. Key-Value pairs from document metadata
        for key, value in document.metadata.key_values.items():
            _add(
                key,
                _infer_value_type(value),
                f"Value associated with '{key}' in the document.",
                required=True,
            )

        # 2. Table column headers
        for headers in document.metadata.table_headers:
            for col in headers:
                _add(
                    col,
                    "string",
                    f"Tabular column '{col}' extracted from document table.",
                )

        # 3. Document headings (as section-level fields when short and label-like)
        for heading in document.metadata.headings:
            if 1 <= len(heading.split()) <= 5:
                _add(
                    heading,
                    "string",
                    f"Key content under section heading '{heading}'.",
                )

        # 4. Regex-detected common entity types
        text = document.text
        if _DATE_RE.search(text):
            _add("date", "date", "Date mentions found in the document.")
        if _EMAIL_RE.search(text):
            _add("email", "string", "Email addresses found in the document.")
        if _URL_RE.search(text):
            _add("url", "string", "URLs found in the document.")
        if _CURRENCY_RE.search(text):
            _add("monetary_amount", "number", "Monetary amounts found in the document.")
        if _PERCENT_RE.search(text):
            _add("percentage", "number", "Percentage figures found in the document.")

        # 5. Statistical keyword fallback if very few structural fields were found
        if len(fields) < 3:
            tokens = [
                w.lower()
                for w in _WORD_RE.findall(text)
                if w.lower() not in _STOPWORDS
            ]
            for word, _count in Counter(tokens).most_common(5):
                _add(
                    word,
                    "string",
                    f"Key term or concept related to '{word}'.",
                )

        if max_fields is not None and max_fields > 0:
            fields = fields[:max_fields]

        prompt_parts = [
            "Extract the identified fields verbatim from the document in order of appearance."
        ]
        if instructions:
            prompt_parts.append(f"Additional guidance: {instructions}")

        examples = (
            _synthesize_deterministic_examples(document, fields)
            if generate_examples is True
            else []
        )

        return ExtractionSchema(
            name="deterministic_schema",
            description=f"Heuristically inferred schema for {document.metadata.format} document.",
            prompt_description=" ".join(prompt_parts),
            fields=fields,
            examples=examples,
        )
