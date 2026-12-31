# DocMind – PDF Question-Answering API

A production-ready RAG (Retrieval-Augmented Generation) API built with **FastAPI** and **ChromaDB** that lets you upload any PDF and ask natural-language questions about its content.

---

## Features

- 📄 **PDF Upload** – Drag-and-drop or browse to upload PDFs up to 50 MB
- 🧠 **Semantic Embeddings** – Uses `all-MiniLM-L6-v2` from Sentence Transformers
- 🗄️ **Persistent Vector Store** – ChromaDB with on-disk persistence
- 💬 **Intelligent Q&A** – Top-3 chunk retrieval + LLaMA 3.3 70B answer generation
- 🛡️ **Hallucination Mitigation** – Strict grounded prompting + similarity thresholds
- 🎨 **Beautiful UI** – Dark-mode glassmorphism frontend with animated chat

---

## Tech Stack

| Layer | Technology |
|---|---|
| API Framework | FastAPI |
| PDF Parsing | PyMuPDF (fitz) |
| Text Chunking | LangChain `RecursiveCharacterTextSplitter` |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| Vector Database | ChromaDB (persistent) |
| LLM | LLaMA 3.3 70B via Groq |
| Frontend | Vanilla HTML / CSS / JS |

---

## Setup Instructions

### 1. Prerequisites

- Python 3.10+
- A [Groq API key](https://console.groq.com)

### 2. Clone / Navigate to Project

```bash
cd travel_ai_agent
```

### 3. Create and activate virtual environment

```bash
python -m venv .venv
source .venv/bin/activate   # macOS/Linux
# .venv\Scripts\activate    # Windows
```

### 4. Install dependencies

```bash
pip install -r requirements_pdf_qa.txt
```

> **Note:** `sentence-transformers` will download the `all-MiniLM-L6-v2` model (~90 MB) on first run. This is cached locally for subsequent runs.

### 5. Configure environment

Ensure your `.env` file contains:

```env
GROQ_API_KEY=your_groq_api_key_here
```

### 6. Run the server

```bash
python run_pdf_qa.py
```

The API starts at **http://localhost:8001**

Open your browser and navigate to **http://localhost:8001** for the UI.

---

## API Endpoints

### `GET /health`
Health check.
```json
{ "status": "ok", "service": "pdf-qa-api" }
```

### `POST /upload`
Upload a PDF file.
- **Body**: `multipart/form-data` with `file` field
- **Returns**: `{ message, filename, total_chunks, collection_name }`

### `POST /ask`
Ask a question about an uploaded document.
- **Body**: `{ "question": "...", "collection_name": "..." }`
- **Returns**: `{ answer, retrieved_chunks: [{content, chunk_index, distance}], collection_name }`

### `GET /`
Serves the frontend UI.

---

## Interactive API Docs

FastAPI auto-generates Swagger UI at:
```
http://localhost:8001/docs
```

---

## Technical Design Note

### Chunk Size and Overlap

The implementation uses **chunk_size=500 characters** with **chunk_overlap=100 characters**, applied through LangChain's `RecursiveCharacterTextSplitter`.

**Why 500 characters?** A 500-character chunk maps to roughly 80–120 words – enough to contain a complete thought, argument, or fact without becoming so large that it dilutes the embedding signal. Very small chunks (e.g., 100 chars) often lack context and produce noisy embeddings; very large chunks (e.g., 2000 chars) cause the embedding to represent too many concepts at once, harming precision. At 500 chars, the `all-MiniLM-L6-v2` model (which was trained on sentence-level sequences) produces its most meaningful embeddings.

**Why 100 characters overlap?** Answers are often split across paragraph boundaries. A 20% overlap (100/500) ensures that transitional sentences and key clauses spanning two consecutive chunks are captured in at least one of them. This reduces the risk of missing an answer that sits at a natural text boundary.

### Hallucination Mitigation

The system employs three complementary defences:

1. **Strict system prompt**: The LLM is explicitly instructed to answer *only* from the provided context blocks and to refuse to use external knowledge. It is told to reply with the exact fallback string if context is insufficient.
2. **Cosine distance threshold**: Retrieved chunks are filtered by a maximum cosine distance of `1.4`. If all top-K chunks exceed this threshold (i.e., nothing in the document is semantically close to the query), the LLM is bypassed entirely and the fallback message is returned directly – eliminating any possibility of fabrication.
3. **Response normalisation**: Even if the LLM is called, its output is scanned for phrases like "could not find" or "not in the document" and normalised to the canonical fallback string for consistency.

### Supporting Multiple Users

The current architecture uses the PDF filename as the ChromaDB collection name. To support multiple users:

1. **User/session scoping**: Prefix the collection name with a `user_id` or `session_id` (e.g., `{user_id}_{filename}`). This isolates each user's documents.
2. **Authentication**: Add OAuth2/JWT middleware to FastAPI to authenticate and identify users before any upload or query.
3. **Database for metadata**: Store a mapping of `user_id → [collection_names]` in PostgreSQL or Redis so users can list and switch between their uploaded documents.
4. **Horizontal scaling**: ChromaDB supports a client-server mode where the vector store runs as a separate service, allowing multiple FastAPI instances to share a single ChromaDB cluster behind a load balancer.
5. **File size and rate limits**: Enforce per-user quotas to prevent resource exhaustion.

---

## Project Structure

```
travel_ai_agent/
├── pdf_qa/
│   ├── __init__.py
│   ├── api.py              # FastAPI endpoints
│   ├── ingestion.py        # PDF parsing, chunking, embedding, ChromaDB storage
│   ├── retrieval.py        # Similarity search + LLM answer generation
│   ├── models.py           # Pydantic schemas
│   ├── chroma_store/       # Persisted vector data (git-ignored)
│   └── static/
│       └── index.html      # Frontend UI
├── run_pdf_qa.py           # Server entry point
└── requirements_pdf_qa.txt # Dependencies
```

---

## License

MIT
