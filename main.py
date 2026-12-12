
from fastapi import FastAPI

app = FastAPI(title="DQ Chunker")

@app.get("/")
def home():
    return {
        "message": "Welcome to DQ Chunker!",
        "status": "Application is running"
    }

@app.get("/health")
def health():
    return {"status": "healthy"}
