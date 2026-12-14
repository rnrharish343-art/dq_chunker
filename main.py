from io import BytesIO
from pathlib import Path
import re

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator
from pypdf import PdfReader
from pypdf.errors import PdfReadError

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


@app.post("/chunk/pdf")
async def create_pdf_chunks(
    file: UploadFile = File(...),
    chunk_size: int = Query(default=100, gt=0),
    overlap: int = Query(default=10, ge=0),
):
    if overlap >= chunk_size:
        raise HTTPException(
            status_code=422,
            detail="overlap must be smaller than chunk_size",
        )

    file_contents = await file.read()
    if b"%PDF-" not in file_contents[:1024]:
        raise HTTPException(
            status_code=415,
            detail="Uploaded file is not a PDF",
        )

    chunks = []
    try:
        reader = PdfReader(BytesIO(file_contents))

        if reader.is_encrypted:
            raise HTTPException(
                status_code=400,
                detail="Password-protected PDFs are not supported",
            )

        for page_number, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text()
            if not page_text:
                continue

            # Chunk each page separately so every result has one source page.
            for chunk in chunk_text(page_text, chunk_size, overlap):
                chunk["chunk_id"] = len(chunks)
                chunk["page_number"] = page_number
                chunks.append(chunk)
    except PdfReadError as error:
        raise HTTPException(
            status_code=400,
            detail="Unable to read the uploaded PDF",
        ) from error

    return {
        "total_chunks": len(chunks),
        "chunk_size": chunk_size,
        "overlap": overlap,
        "chunks": chunks,
    }


app.mount(
    "/",
    StaticFiles(directory=Path(__file__).parent / "frontend", html=True),
    name="frontend",
)
