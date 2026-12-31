"""
PDF Ingestion Pipeline
----------------------
Handles PDF text extraction, text chunking, embedding generation,
and storage into ChromaDB with persistence.

Chunking Strategy:
- chunk_size=500, chunk_overlap=100 (character-based approximation).
  This provides enough context per chunk while the overlap prevents
  answers from being fragmented across chunk boundaries.
"""
from __future__ import annotations

import os
import re
import uuid
import logging
from pathlib import Path
from typing import Optional

import fitz  # PyMuPDF
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)

# ── Constants ────────────────────────────────────────────────────────────────
CHUNK_SIZE = 500        # characters
CHUNK_OVERLAP = 100     # characters overlap between consecutive chunks
EMBED_MODEL_NAME = "all-MiniLM-L6-v2"
CHROMA_PERSIST_DIR = str(Path(__file__).parent / "chroma_store")

# ── Singletons (loaded once) ─────────────────────────────────────────────────
_embed_model: Optional[SentenceTransformer] = None
_chroma_client: Optional[chromadb.PersistentClient] = None


def get_embed_model() -> SentenceTransformer:
    global _embed_model
    if _embed_model is None:
        logger.info("Loading embedding model: %s", EMBED_MODEL_NAME)
        _embed_model = SentenceTransformer(EMBED_MODEL_NAME)
    return _embed_model  # type: ignore[return-value]


def get_chroma_client() -> chromadb.PersistentClient:
    global _chroma_client
    if _chroma_client is None:
        os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
    return _chroma_client  # type: ignore[return-value]


# ── Core Functions ────────────────────────────────────────────────────────────

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract all text from a PDF given its raw bytes."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages_text = []
    for page in doc:
        text = page.get_text("text")
        pages_text.append(text)
    doc.close()
    full_text = "\n".join(pages_text)
    # Collapse excessive whitespace while preserving paragraph breaks
    full_text = re.sub(r"\n{3,}", "\n\n", full_text)
    return full_text.strip()


def chunk_text(text: str) -> list[str]:
    """Split text into overlapping chunks using LangChain's recursive splitter."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_text(text)
    return [c.strip() for c in chunks if c.strip()]


def embed_chunks(chunks: list[str]) -> list[list[float]]:
    """Generate embeddings for a list of text chunks."""
    model = get_embed_model()
    embeddings = model.encode(chunks, show_progress_bar=False, convert_to_numpy=True)
    return embeddings.tolist()


def store_in_chroma(
    chunks: list[str],
    embeddings: list[list[float]],
    collection_name: str,
) -> chromadb.Collection:
    """Store chunks and their embeddings into a named ChromaDB collection.

    If a collection with the same name already exists, it is deleted first
    so re-uploading the same file always produces a fresh index.
    """
    client = get_chroma_client()

    # Drop existing collection if present (idempotent re-upload)
    existing = [c.name for c in client.list_collections()]
    if collection_name in existing:
        client.delete_collection(collection_name)

    collection = client.create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )

    ids = [str(uuid.uuid4()) for _ in chunks]
    metadatas = [{"chunk_index": i} for i in range(len(chunks))]

    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=chunks,
        metadatas=metadatas,
    )
    logger.info("Stored %d chunks in collection '%s'", len(chunks), collection_name)
    return collection


def ingest_pdf(pdf_bytes: bytes, collection_name: str) -> dict:
    """Full ingestion pipeline: extract → chunk → embed → store.

    Returns a summary dict with chunk count and collection name.
    """
    logger.info("Starting ingestion for collection: %s", collection_name)

    text = extract_text_from_pdf(pdf_bytes)
    if not text:
        raise ValueError("No text could be extracted from the PDF.")

    chunks = chunk_text(text)
    logger.info("Created %d chunks", len(chunks))

    embeddings = embed_chunks(chunks)
    store_in_chroma(chunks, embeddings, collection_name)

    return {
        "total_chunks": len(chunks),
        "collection_name": collection_name,
    }
