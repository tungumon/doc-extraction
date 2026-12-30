"""doc_extraction: Automated per-document schema discovery and extraction on google/langextract."""

from doc_extraction.discovery import (
    DeterministicStrategy,
    HybridStrategy,
    LLMStrategy,
    SchemaGenerator,
    SchemaStrategy,
    StrategyType,
    discover_schema,
)
from doc_extraction.extractor import Extractor, extract
from doc_extraction.loaders import SUPPORTED_EXTENSIONS, DocumentLoader, load_document
from doc_extraction.models import (
    DocExtractionError,
    Document,
    DocumentMetadata,
    EmptyDocumentError,
    ExtractedItem,
    ExtractionResult,
    ExtractionSchema,
    LangExtractConfig,
    SchemaExample,
    SchemaExampleExtraction,
    SchemaField,
    UnsupportedDocumentFormatError,
)

__version__ = "0.1.0"

__all__ = [
    "DeterministicStrategy",
    "DocExtractionError",
    "Document",
    "DocumentLoader",
    "DocumentMetadata",
    "EmptyDocumentError",
    "ExtractedItem",
    "ExtractionResult",
    "ExtractionSchema",
    "Extractor",
    "HybridStrategy",
    "LLMStrategy",
    "LangExtractConfig",
    "SUPPORTED_EXTENSIONS",
    "SchemaExample",
    "SchemaExampleExtraction",
    "SchemaField",
    "SchemaGenerator",
    "SchemaStrategy",
    "StrategyType",
    "UnsupportedDocumentFormatError",
    "__version__",
    "discover_schema",
    "extract",
    "load_document",
]
