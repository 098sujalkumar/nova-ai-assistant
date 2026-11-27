# AI Research Assistant (RAG)

A full-stack RAG application for uploading PDFs, asking questions with **source citations**, **conversation memory**, **multiple document support**, **hybrid search** (BM25 + vector), **OCR for scanned PDFs**, and **streaming responses**.

## Features

| Feature | Description |
|---------|-------------|
| PDF Upload | Upload one or many PDFs; text is extracted and chunked |
| Q&A with Citations | Answers grounded in retrieved chunks with filename & page |
| Conversation Memory | Per-session chat history informs follow-up questions |
| Multiple PDFs | Search all docs or filter by selected documents |
| Hybrid Search | Combines ChromaDB vector search with BM25 keyword search |
| OCR | Auto-detects scanned PDFs and runs Tesseract OCR |
| Streaming | Server-Sent Events for token-by-token responses |

## Tech Stack

- **Backend:** Python, FastAPI, LangChain, ChromaDB, OpenAI
- **Frontend:** Next.js 14, React, TypeScript
- **Infra:** Docker, Docker Compose

## Quick Start

### 1. Configure environment

```bash
cp .env.example .env
# Edit .env — set GEMINI_API_KEY (default) or OPENAI_API_KEY
```

Supports **Google Gemini** (default) or **OpenAI**. Set `LLM_PROVIDER=gemini` or `LLM_PROVIDER=openai` in `.env`.

### 2. Run with Docker

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- API docs: http://localhost:8000/docs

### 3. Run locally (development)

**Backend:**

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# macOS: install OCR deps
brew install tesseract poppler

export OPENAI_API_KEY=sk-...
uvicorn app.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/documents/upload` | Upload PDF (multipart) |
| GET | `/api/documents` | List uploaded documents |
| DELETE | `/api/documents/{id}` | Remove document |
| POST | `/api/chat` | Ask question (JSON, supports `stream: true`) |
| POST | `/api/sessions` | Create new conversation session |
| GET | `/api/sessions` | List sessions |

### Chat request example

```json
{
  "question": "What are the main findings?",
  "session_id": "optional-uuid",
  "document_ids": ["optional-doc-filter"],
  "stream": true
}
```

Streaming returns SSE events: `meta` (session + citations), `token`, `done`.

## Architecture

```
PDF Upload → Text Extract / OCR → Chunk → ChromaDB (embeddings)
                                              ↓
User Question → Hybrid Retriever (Vector + BM25) → Context + Memory → LLM → Answer + Citations
```

## Project Structure

```
├── backend/
│   ├── app/
│   │   ├── api/routes.py          # REST endpoints
│   │   ├── services/
│   │   │   ├── document_processor.py  # PDF + OCR + chunking
│   │   │   ├── vector_store.py        # ChromaDB
│   │   │   ├── hybrid_search.py       # BM25 + vector fusion
│   │   │   ├── memory.py              # Session memory
│   │   │   └── rag_chain.py           # RAG + streaming
│   │   └── main.py
│   └── Dockerfile
├── frontend/
│   └── src/
│       ├── components/            # Upload, Chat, Documents, Citations
│       └── lib/api.ts             # API client + SSE parser
└── docker-compose.yml
```

## Configuration

See `.env.example` for all options including chunk size, retrieval count, hybrid weights, and OCR thresholds.

## License

MIT
