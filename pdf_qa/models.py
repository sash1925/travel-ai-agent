from pydantic import BaseModel
from typing import List, Optional


class UploadResponse(BaseModel):
    message: str
    filename: str
    total_chunks: int
    collection_name: str


class QuestionRequest(BaseModel):
    question: str
    collection_name: str


class RetrievedChunk(BaseModel):
    content: str
    chunk_index: int
    distance: Optional[float] = None


class AnswerResponse(BaseModel):
    answer: str
    retrieved_chunks: List[RetrievedChunk]
    collection_name: str
