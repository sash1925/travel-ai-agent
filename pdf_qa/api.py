"""
FastAPI Application
--------------------
Exposes the PDF Q&A endpoints and serves the frontend UI.
"""

import logging
import re
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from pdf_qa.ingestion import ingest_pdf
from pdf_qa.retrieval import answer_question
from pdf_qa.models import UploadResponse, QuestionRequest, AnswerResponse

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="PDF Q&A API",
    description="Upload a PDF and ask questions about its content using RAG.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).parent / "static"


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "pdf-qa-api"}


@app.post("/upload", response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    """
    Upload a PDF file. The system will:
    1. Extract text from the PDF.
    2. Chunk it into overlapping segments.
    3. Generate embeddings using all-MiniLM-L6-v2.
    4. Store everything in ChromaDB with persistence.

    Returns the collection name to use for subsequent /ask calls.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    max_size_mb = 50
    pdf_bytes = await file.read()
    if len(pdf_bytes) > max_size_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File too large. Maximum size is {max_size_mb} MB.")

    # Derive a safe collection name from the filename
    safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", Path(file.filename).stem)
    collection_name = safe_name[:60]   # ChromaDB name length limit

    try:
        result = ingest_pdf(pdf_bytes, collection_name)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.exception("Ingestion failed")
        raise HTTPException(status_code=500, detail=f"Ingestion error: {str(e)}")

    return UploadResponse(
        message="PDF uploaded and indexed successfully.",
        filename=file.filename,
        total_chunks=result["total_chunks"],
        collection_name=result["collection_name"],
    )


@app.post("/ask", response_model=AnswerResponse)
async def ask_question(request: QuestionRequest):
    """
    Ask a question about a previously uploaded PDF.

    Provide the `collection_name` returned from /upload and your question.
    Returns the generated answer and the top-3 retrieved chunks used as context.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        result = answer_question(request.question, request.collection_name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.exception("Answer generation failed")
        raise HTTPException(status_code=500, detail=f"Answer generation error: {str(e)}")

    return result


# ── Static Files & UI ─────────────────────────────────────────────────────────

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def serve_ui():
    """Serve the frontend UI."""
    return FileResponse(str(STATIC_DIR / "index.html"))
