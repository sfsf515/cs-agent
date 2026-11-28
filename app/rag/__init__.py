"""Public surface of the retrieval workstream."""

from app.rag.chunker import chunk_doc, chunk_docs
from app.rag.citations import build_citations, snippet
from app.rag.embedder import Embedder
from app.rag.ingest import ingest, load_policy_file, load_product_record, parse_frontmatter
from app.rag.retriever import Retriever, get_retriever, tokenize
from app.rag.store import BaseVectorStore, LocalVectorStore, default_store_path

__all__ = [
    "BaseVectorStore",
    "Embedder",
    "LocalVectorStore",
    "Retriever",
    "build_citations",
    "chunk_doc",
    "chunk_docs",
    "default_store_path",
    "get_retriever",
    "ingest",
    "load_policy_file",
    "load_product_record",
    "parse_frontmatter",
    "snippet",
    "tokenize",
]