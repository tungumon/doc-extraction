# Document Ingestion Specification

## Purpose
Loads unstructured documents from raw strings or local files across PDF, DOCX, HTML, Markdown, and plain text formats into a normalized document representation with extracted text and structural cues for downstream schema discovery and extraction.

## ADDED Requirements

### Requirement: Built-in multi-format file loading
The library SHALL load documents out of the box from local file paths in PDF (`.pdf`), DOCX (`.docx`), HTML (`.html`, `.htm`), Markdown (`.md`, `.markdown`), and plain text (`.txt`) formats without requiring external caller-supplied parsers.

#### Scenario: Load a PDF file
- **WHEN** the caller passes a path to a valid `.pdf` file to the document loader
- **THEN** the loader returns a `Document` containing the extracted plain text and source metadata (file path and detected format `"pdf"`)

#### Scenario: Load a DOCX file
- **WHEN** the caller passes a path to a valid `.docx` file to the document loader
- **THEN** the loader returns a `Document` containing paragraph and table text plus structural cues (such as heading texts and table headers)

#### Scenario: Load an HTML file
- **WHEN** the caller passes a path to a valid `.html` or `.htm` file to the document loader
- **THEN** the loader strips non-content markup (such as `<script>` and `<style>`) and returns a `Document` containing visible text and heading/table structural cues

#### Scenario: Load a Markdown or plain text file
- **WHEN** the caller passes a path to a `.md`, `.markdown`, or `.txt` file to the document loader
- **THEN** the loader returns a `Document` containing the text content and, for Markdown, extracted heading cues

### Requirement: Raw string input support
The library SHALL accept raw text strings directly as input without requiring the caller to write a file to disk.

#### Scenario: Load raw plain text
- **WHEN** the caller passes a raw `str` to the document loader (or directly to Stage 1 / Stage 2)
- **THEN** the loader wraps it into a `Document` with `format="text"` and preserves the exact text content

### Requirement: Structural cue extraction
The document loader SHALL capture lightweight structural cues (such as section headings, key-value labels, and table column headers when present) alongside the normalized text so `deterministic` and `hybrid` schema discovery strategies can use them.

#### Scenario: Structural cues available on loaded document
- **WHEN** a document with headings or tables is loaded
- **THEN** the resulting `Document` exposes those structural cues in a structured metadata field while keeping `Document.text` as clean text suitable for `langextract`

### Requirement: Unsupported or unreadable input handling
The library SHALL raise a clear, typed error when given a missing file, an unsupported file extension, or an empty/unreadable document.

#### Scenario: Unsupported file extension
- **WHEN** the caller passes a path with an unsupported extension (e.g., `.xlsx` or `.png`)
- **THEN** the loader raises an `UnsupportedDocumentFormatError` listing the supported formats

#### Scenario: Missing file path
- **WHEN** the caller passes a `Path` that does not exist on disk
- **THEN** the loader raises `FileNotFoundError`
