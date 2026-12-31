"""Entry point: launch the PDF Q&A API server."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "pdf_qa.api:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info",
    )
