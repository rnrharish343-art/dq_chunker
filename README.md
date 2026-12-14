# DQ Chunker

**An AI-powered document processing application for intelligent text chunking and summarization.**

[![Python](https://img.shields.io/badge/Python-3.12-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4)](https://ai.google.dev/)

**Live Demo:** https://dq-chunker.onrender.com/

## Overview

DQ Chunker is a web-based document processing tool that splits large text and PDF documents into smaller, manageable chunks. It also uses Google's Gemini API to generate AI-powered summaries, helping users understand lengthy documents more efficiently.

## Features

- **Text Chunking:** Split long text into smaller chunks.
- **PDF Processing:** Extract text from uploaded PDF documents and divide it into chunks.
- **Custom Chunk Settings:** Configure chunk size and overlap.
- **AI Summarization:** Generate summaries using Google Gemini.
- **Summary Length:** Choose short, medium, or detailed summaries.
- **Copy to Clipboard:** Copy generated chunks and summaries.
- **Export Options:** Download chunks and summaries as TXT or PDF files.
- **Web Interface:** Simple and user-friendly frontend.

## Tech Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| AI Integration | Google Gemini API |
| Document Processing | PDF text extraction |
| Deployment | Render |

## Project Architecture

```text
DQ-Chunker/
│
├── main.py
├── requirements.txt
├── test_main.py
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── .env
└── .gitignore
```

*The folder structure above is illustrative; adjust it if your actual files differ.*

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/rnrharish343-art/dq_chunker.git
cd dq_chunker
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Get an API key from [Google AI Studio](https://aistudio.google.com/).

**Security:** Never upload your `.env` file or expose your API key publicly.

### 5. Run the application

```bash
uvicorn main:app --reload
```

Open:

```text
http://127.0.0.1:8000
```

## How It Works

1. Enter text or upload a PDF document.
2. Configure the chunk size and overlap.
3. Generate document chunks.
4. Request an AI-generated summary.
5. Select the preferred summary length.
6. Copy or export the generated content.

## Future Improvements

- DOCX and Markdown document support.
- OCR for scanned PDF documents.
- Advanced semantic chunking.
- Embedding generation.
- Vector database integration.
- Retrieval-Augmented Generation (RAG).
- Document question-answering system.

## Deployment

The application is deployed using Render.

**Live Application:** https://dq-chunker.onrender.com/

## Author

Developed as a hands-on project exploring document processing, backend development, and AI integration.

**GitHub:** https://github.com/rnrharish343-art

---

*Built with Python, FastAPI, and Google Gemini.*
