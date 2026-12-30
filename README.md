# doc-extraction

A Python library built on top of [`google/langextract`](https://github.com/google/langextract) that adds a decoupled preceding stage to automatically analyze any unstructured document and generate an editable, tool-agnostic extraction schema.

## Features

- **Library-only Python API** (no CLI) returning in-memory Python objects so downstream persistence (JSON, CSV, relational DBs, etc.) stays completely open.
- **Built-in multi-format ingestion:** PDF (`.pdf`), DOCX (`.docx`), HTML (`.html`, `.htm`), Markdown (`.md`, `.markdown`), plain text (`.txt`), and raw Python strings.
- **Explicit Strategy pattern for Stage 1 schema discovery:** Caller explicitly selects `"deterministic"` (zero-LLM heuristics), `"llm"` (via `langextract`'s Gemini/OpenAI/Ollama providers), or `"hybrid"` (deterministic cues refined by an LLM).
- **Tool-agnostic `ExtractionSchema` with adapters & disk persistence:** Inspect or edit fields in Python, convert via `.to_langextract()`, `.to_json(path=...)`, and `.to_csv(path=...)`, and reload with `ExtractionSchema.from_json(...)` or `ExtractionSchema.from_csv(...)`.
- **Decoupled Stage 2 extraction:** Pass a Stage 1 schema (optionally modified) to `extract(...)`, or skip Stage 1 entirely with your own schema.

## Installation

```bash
pip install -e ".[dev]"
```

## Quick Start

### 1. Stage 1 -> Inspect / Edit Schema -> Stage 2 Extraction

```python
from pathlib import Path
from doc_extraction import SchemaField, discover_schema, extract, load_document

doc = load_document(Path("invoice.pdf"))

# Stage 1: strategy is required ("deterministic", "llm", or "hybrid")
schema = discover_schema(doc, strategy="hybrid", model_id="gemini-3.5-flash")

# Programmatically customize the discovered schema
schema.add_field(SchemaField(name="payment_terms", type="string", description="Net terms"))
schema.to_json(path="invoice_schema.json")
schema.to_csv(path="invoice_schema.csv")

# Stage 2: run google/langextract with the schema
result = extract(doc, schema, model_id="gemini-3.5-flash")
result.to_json(path="invoice_extracted.json")
result.to_csv(path="invoice_extracted.csv")
```

### 2. Skip Stage 1 with a Custom or Saved Schema

```python
from doc_extraction import ExtractionSchema, SchemaField, extract

schema = ExtractionSchema(
    name="contract",
    prompt_description="Extract parties and effective date verbatim.",
    fields=[
        SchemaField(name="party", type="string", required=True),
        SchemaField(name="effective_date", type="date", required=True),
    ],
)

# Or reload from disk:
# schema = ExtractionSchema.from_json("invoice_schema.json")

result = extract("Agreement between Acme Corp and Beta LLC effective 2026-06-01.", schema)
data = result.to_dict()
```

### 3. Offline Deterministic Schema Discovery (Zero LLM Calls)

```python
from doc_extraction import discover_schema

schema = discover_schema(
    "Invoice Number: INV-42\nIssue Date: 2026-05-01\nTotal: $1,200.00\n",
    strategy="deterministic",
)
lx_config = schema.to_langextract()
```
