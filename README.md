# doc-extraction

A Python library built on top of [`google/langextract`](https://github.com/google/langextract) that adds a decoupled preceding stage to automatically analyze any unstructured document and generate an editable, tool-agnostic extraction schema.

## Motivation

Sometimes you just want to turn unstructured documents into structured data for your database without hand-writing extraction schemas from scratch every time—especially when you deal with a wide variety of document types.

`doc-extraction` bridges that gap by inspecting each document first to propose a ready-to-use extraction schema that you can inspect, tweak programmatically, export to JSON/CSV, and feed straight into `google/langextract` (or skip Stage 1 whenever you already have a schema). The extracted results are returned as plain Python objects so you can insert them into your relational database, save them as JSON/CSV, or wire them into whatever pipeline comes next.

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

## API Key & Model Provider Setup

`doc_extraction` delegates LLM client creation to `google/langextract`'s provider factory in both Stage 1 (`llm` / `hybrid`) and Stage 2 (`extract`). Based on `model_id`, `langextract` auto-selects the client and resolves credentials in this order:

1. **Environment variables** (picked up automatically when `api_key` is omitted):
   ```bash
   # Gemini (default model_id="gemini-3.5-flash")
   export GEMINI_API_KEY="your-gemini-key"
   # or: export LANGEXTRACT_API_KEY="your-key"

   # OpenAI (requires: pip install "langextract[openai]")
   export OPENAI_API_KEY="your-openai-key"

   # Ollama (local, no API key required)
   export OLLAMA_BASE_URL="http://localhost:11434"
   ```
2. **Explicit arguments** passed to `discover_schema(...)` or `extract(...)`:
   ```python
   # Cloud provider with explicit api_key
   schema = discover_schema(doc, strategy="hybrid", model_id="gemini-3.5-flash", api_key="your-key")
   result = extract(doc, schema, model_id="gemini-3.5-flash", api_key="your-key")

   # Local Ollama
   schema = discover_schema(doc, strategy="llm", model_id="gemma2:2b", model_url="http://localhost:11434")
   result = extract(doc, schema, model_id="gemma2:2b", model_url="http://localhost:11434")

   # OpenAI-compatible or custom provider kwargs / pre-built langextract model
   schema = discover_schema(
       doc,
       strategy="llm",
       model_id="my-model",
       provider="openai",
       provider_kwargs={"api_key": "sk-...", "base_url": "https://..."},
   )
   ```

> **Note:** `strategy="deterministic"` runs completely offline with zero LLM calls and requires no API keys.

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

### 4. Seamless Local Ollama Workflow

When targeting an Ollama model (such as `gemma2:2b`), Stage 1 automatically synthesizes grounded few-shot `SchemaExample` entries and Stage 2 automatically omits `output_schema` (which `google/langextract`'s Ollama provider does not support):

```python
from doc_extraction import discover_schema, extract

doc = "Invoice Number: INV-42\nVendor: Acme Corp\nTotal: $1,200.00\n"
schema = discover_schema(doc, strategy="hybrid", model_id="gemma2:2b", model_url="http://localhost:11434")
result = extract(doc, schema, model_id="gemma2:2b", model_url="http://localhost:11434")
```

