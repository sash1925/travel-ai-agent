from __future__ import annotations

"""
Retrieval & Answer Generation
------------------------------
Embeds a user question, retrieves the top-3 most relevant chunks from
ChromaDB, builds a grounded prompt, and calls the Groq LLM to generate
an answer strictly based on the provided context.

Hallucination Mitigation:
1. The system prompt explicitly forbids the LLM from using outside knowledge.
2. A similarity-distance threshold filters out poor matches before LLM call.
3. The fallback message is returned directly (no LLM call) when context
   is insufficient, avoiding any risk of fabrication.
"""


import logging
from typing import Optional

import chromadb
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

from pdf_qa.ingestion import get_embed_model, get_chroma_client
from pdf_qa.models import RetrievedChunk, AnswerResponse

logger = logging.getLogger(__name__)

# ── Configuration ─────────────────────────────────────────────────────────────
TOP_K = 3
DISTANCE_THRESHOLD = 1.4   # cosine distance; lower is more similar (0 = identical)
FALLBACK_ANSWER = "I could not find relevant information in the document."

SYSTEM_PROMPT = """You are a precise document question-answering assistant.

Rules you MUST follow:
1. Answer ONLY using the information in the CONTEXT provided below.
2. Do NOT use any external knowledge, training data, or assumptions.
3. If the context does not contain sufficient information to answer the question,
   respond with exactly: "I could not find relevant information in the document."
4. Be concise and direct. Quote from the context when helpful.
5. Never make up facts, names, dates, or numbers."""


def _get_collection(collection_name: str) -> Optional[chromadb.Collection]:
    client = get_chroma_client()
    existing = [c.name for c in client.list_collections()]
    if collection_name not in existing:
        return None
    return client.get_collection(collection_name)


def retrieve_chunks(question: str, collection_name: str) -> list[dict]:
    """Embed the question and return the top-K closest chunks from ChromaDB."""
    collection = _get_collection(collection_name)
    if collection is None:
        raise ValueError(f"Collection '{collection_name}' not found. Please upload a PDF first.")

    model = get_embed_model()
    q_embedding = model.encode([question], convert_to_numpy=True).tolist()

    results = collection.query(
        query_embeddings=q_embedding,
        n_results=min(TOP_K, collection.count()),
        include=["documents", "distances", "metadatas"],
    )

    chunks = []
    for doc, dist, meta in zip(
        results["documents"][0],
        results["distances"][0],
        results["metadatas"][0],
    ):
        chunks.append({
            "content": doc,
            "distance": dist,
            "chunk_index": meta.get("chunk_index", -1),
        })

    logger.info("Retrieved %d chunks, distances: %s", len(chunks), [c["distance"] for c in chunks])
    return chunks


def generate_answer(question: str, chunks: list[dict]) -> str:
    """Build a grounded prompt and call the Groq LLM."""
    context_parts = []
    for i, chunk in enumerate(chunks, 1):
        context_parts.append(f"[Chunk {i}]\n{chunk['content']}")
    context = "\n\n".join(context_parts)

    human_message = f"""CONTEXT:
{context}

QUESTION: {question}

ANSWER:"""

    llm = ChatGroq(model="llama-3.3-70b-versatile")
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=human_message),
    ]

    response = llm.invoke(messages)
    return response.content.strip()


def answer_question(question: str, collection_name: str) -> AnswerResponse:
    """Full retrieval + generation pipeline."""
    raw_chunks = retrieve_chunks(question, collection_name)

    # Filter out chunks that are too dissimilar
    relevant_chunks = [c for c in raw_chunks if c["distance"] <= DISTANCE_THRESHOLD]

    if not relevant_chunks:
        logger.info("No relevant chunks found (all distances > threshold). Returning fallback.")
        return AnswerResponse(
            answer=FALLBACK_ANSWER,
            retrieved_chunks=[
                RetrievedChunk(
                    content=c["content"],
                    chunk_index=c["chunk_index"],
                    distance=c["distance"],
                )
                for c in raw_chunks
            ],
            collection_name=collection_name,
        )

    answer = generate_answer(question, relevant_chunks)

    # If LLM echoes the fallback or says it can't answer, normalise it
    if "could not find" in answer.lower() or "not in the" in answer.lower():
        answer = FALLBACK_ANSWER

    return AnswerResponse(
        answer=answer,
        retrieved_chunks=[
            RetrievedChunk(
                content=c["content"],
                chunk_index=c["chunk_index"],
                distance=c["distance"],
            )
            for c in raw_chunks   # Always return all top-3 for transparency
        ],
        collection_name=collection_name,
    )
