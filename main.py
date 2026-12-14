import re

from fastapi import FastAPI
from pydantic import BaseModel, Field, model_validator

app = FastAPI(title="DQ Chunker")


class ChunkRequest(BaseModel):
    text: str
    chunk_size: int = Field(default=100, gt=0)
    overlap: int = Field(default=10, ge=0)

    @model_validator(mode="after")
    def validate_overlap(self) -> "ChunkRequest":
        if self.overlap >= self.chunk_size:
            raise ValueError("overlap must be smaller than chunk_size")
        return self


def chunk_text(
    text: str,
    chunk_size: int,
    overlap: int = 0,
) -> list[dict[str, int | str]]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero")
    if overlap < 0:
        raise ValueError("overlap must be zero or greater")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    # Keep each word's original position so metadata refers to the source text.
    words = list(re.finditer(r"\S+", text))
    chunks = []
    start = 0

    while start < len(words):
        end = start

        # Add complete words until the next one would exceed the limit.
        while end < len(words):
            candidate_length = words[end].end() - words[start].start()

            if end > start and candidate_length > chunk_size:
                break

            end += 1

            # Keep an overlong word whole, but don't add more words to it.
            if candidate_length > chunk_size:
                break

        chunk_start = words[start].start()
        chunk_end = words[end - 1].end()
        chunks.append({
            "chunk_id": len(chunks),
            "text": text[chunk_start:chunk_end],
            "start_index": chunk_start,
            "end_index": chunk_end,
        })

        if end == len(words):
            break

        # Reuse whole trailing words up to the approximate overlap size.
        # Excluding the first word guarantees that each loop makes progress.
        overlap_words = 0
        for word_index in range(end - 1, start, -1):
            overlap_length = words[end - 1].end() - words[word_index].start()
            if overlap_length > overlap:
                break
            overlap_words += 1

        start = end - overlap_words

    return chunks


@app.get("/")
def home():
    return {
        "message": "Welcome to DQ Chunker!",
        "status": "Application is running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/chunk")
def create_chunks(request: ChunkRequest):
    chunks = chunk_text(
        request.text,
        request.chunk_size,
        request.overlap,
    )

    return {
        "total_chunks": len(chunks),
        "chunk_size": request.chunk_size,
        "overlap": request.overlap,
        "chunks": chunks
    }
