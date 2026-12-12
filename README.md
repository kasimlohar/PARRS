<div align="center">

# PARRS

**Personalized Academic Retrieval & Revision System**

Ask questions about your own study material and get cited, exam-format answers.

[![Live Demo](https://img.shields.io/badge/Live_Demo-parrs.vercel.app-black?style=flat-square&logo=vercel)](https://parrs.vercel.app)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js 16](https://img.shields.io/badge/Next.js-16-black?style=flat-square&logo=next.js)](https://nextjs.org/)
[![Supabase pgvector](https://img.shields.io/badge/Supabase-PostgreSQL_+_pgvector-3ecf8e?style=flat-square&logo=supabase&logoColor=white)](https://supabase.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)

[Why PARRS](#why-parrs) • [Features](#features) • [How It Works](#how-it-works) • [Tech Stack](#tech-stack) • [Getting Started](#getting-started) • [Evaluation](#evaluation) • [Roadmap](#roadmap)

</div>

---

## Why PARRS

Students preparing for exams have notes spread across PDFs, slides and documents, and searching them is keyword-only. General chatbots answer from their training data, not from the student's syllabus, so answers can be wrong or off-topic.

PARRS is a retrieval-augmented generation (RAG) system that turns a student's own uploaded material into a searchable knowledge base. Every answer comes only from that material and cites the document and page it came from. If the material doesn't contain the answer, PARRS says so instead of guessing.

## Features

- **Upload study material** as PDF, PPTX, DOCX, TXT or Markdown, organised by subject and semester. Duplicate files are detected by SHA-256 hash and skipped.
- **Ask in natural language** and get answers grounded only in your uploads, streamed as they are generated.
- **Six answer modes** for exam practice: Normal, 2-Mark, 5-Mark, Long Answer, MCQ (5 questions with explanations) and Summary.
- **Citations on every answer**: document name, page number, match score and a preview of the source text.
- **Dashboard** with subject, document and query statistics.
- **Private by design**: Supabase authentication and row-level security mean each student can only see their own data.

<!-- TODO: add a screenshot or GIF of the chat with citations, e.g. docs/assets/chat.png -->

## How It Works

```mermaid
flowchart LR
    subgraph Ingestion
        U[Upload] --> X[Extract text<br/>pdfplumber, python-pptx, python-docx]
        X --> C[Chunk<br/>512 tokens, 50 overlap]
        C --> E[Embed<br/>Gemini, 768 dims]
        E --> DB[(Supabase<br/>pgvector + full-text index)]
    end
    subgraph Query
        Q[Question + mode] --> QE[Embed query]
        QE --> V[Vector search<br/>similarity ≥ 0.65]
        QE --> K[Keyword search]
        V --> F[Reciprocal rank fusion]
        K --> F
        F --> R[Cross-encoder rerank<br/>FlashRank]
        R --> T[Add neighbouring chunks<br/>for context]
        T --> G[LLM answer in exam format<br/>Gemini or Groq Llama 3.3 70B]
        G --> S[Streamed answer + citations]
    end
    DB --> V
    DB --> K
```

1. **Ingestion.** Text is extracted page by page, split into overlapping 512-token chunks, embedded in batches and stored in PostgreSQL with pgvector, alongside a full-text index.
2. **Hybrid retrieval.** The question is matched both semantically (vector search, keeping only chunks with at least 0.65 cosine similarity) and by keywords (PostgreSQL full-text search). The two result lists are merged with reciprocal rank fusion.
3. **Reranking.** A CPU-based cross-encoder (FlashRank, `ms-marco-MiniLM-L-12-v2`) re-scores the top 10 candidates and keeps the best 5. Neighbouring chunks are then added for context.
4. **Grounded generation.** The prompt tells the model to answer only from the retrieved chunks, in the selected exam format. The answer streams to the browser over server-sent events with its citations.

**Production hardening:**
- Redis caching of embeddings, retrieval results and answers, with an in-memory fallback.
- Per-user rate limiting (60 requests per minute).
- Request-size limits, security headers and request IDs on every response.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 16 (App Router), TypeScript, Tailwind CSS, shadcn/ui, Vercel AI SDK |
| Backend | FastAPI, Python 3.12, Pydantic |
| Database | Supabase: PostgreSQL, pgvector, Auth, Storage, row-level security |
| Embeddings | Google Gemini `gemini-embedding-001` (768 dimensions) |
| LLM | Google Gemini 2.5 Flash (default), Groq Llama 3.3 70B |
| Reranking | FlashRank cross-encoder (ONNX, CPU) |
| Caching | Redis, with in-memory fallback |
| Deployment | Vercel (frontend); Docker image for the backend (Cloud Run or Render) |

## Project Structure

```text
PARRS/
├── frontend/              Next.js app: dashboard, chat, upload, subjects, settings
│   └── src/app/api/chat/  Streaming proxy to the backend
├── backend/
│   ├── app/
│   │   ├── api/           REST endpoints: subjects, documents, rag-query, dashboard, cache
│   │   ├── services/      ingestion, embeddings, retrieval, reranker, generation, cache
│   │   ├── core/          auth, rate limiting, middleware, Supabase client
│   │   └── utils/         text extraction, chunking, hashing
│   ├── eval/              retrieval and generation evaluation
│   └── Dockerfile
├── supabase/migrations/   tables, pgvector and full-text indexes, search functions
└── docs/PRD.md            product requirements document
```

## Getting Started

### Prerequisites

- Python 3.12+ and Node.js 20+
- A [Supabase](https://supabase.com/) project
- A [Google AI Studio](https://aistudio.google.com/) API key (Gemini); a [Groq](https://console.groq.com/) key is optional
- Redis (optional; PARRS falls back to an in-memory cache)

### 1. Database

Run the SQL files in `supabase/migrations/` in order, using the Supabase SQL editor or the Supabase CLI. They enable pgvector and create the tables, indexes and search functions.

### 2. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in your keys
uvicorn app.main:app --reload --port 8000
```

API docs: [http://localhost:8000/docs](http://localhost:8000/docs) · Health check: `GET /health`

Main environment variables (see `backend/.env.example`):

| Variable | Purpose |
| --- | --- |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET` | Database, storage and auth |
| `GEMINI_API_KEY` | Embeddings and default LLM |
| `DEFAULT_LLM_PROVIDER`, `DEFAULT_LLM_MODEL` | `gemini` or `groq`, and the model name |
| `GROQ_API_KEY` | Needed only when using Groq |
| `REDIS_URL` | Cache; leave unset to use the in-memory fallback |

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Create `frontend/.env.local`:

```bash
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
NEXT_PUBLIC_BACKEND_API_URL=http://localhost:8000
BACKEND_API_URL=http://localhost:8000
```

Open [http://localhost:3000](http://localhost:3000).

## API

All endpoints are under `/api` and require a Supabase access token.

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/rag-query` | Ask a question; streams the answer and citations (server-sent events) |
| `POST` | `/api/documents/upload` | Upload and index a document |
| `GET` / `DELETE` | `/api/documents` | List or delete documents |
| `GET` / `POST` / `PUT` / `DELETE` | `/api/subjects` | Manage subjects |
| `GET` | `/api/dashboard/stats` | Usage statistics |

## Evaluation

PARRS ships with an evaluation harness in `backend/eval/` (details in [backend/eval/README.md](backend/eval/README.md)).

- **Retrieval:** Recall@5, Precision@5, MRR, NDCG@5 and Hit@5, measured against a golden set of questions that an LLM generates from your indexed chunks.
- **Generation:** an LLM-as-judge audit of groundedness, hallucination, citation accuracy and relevance, plus a fast rule-based check that needs no API calls.

```bash
cd backend
python -m eval.run_eval full --user-id <USER_UUID>       # retrieval: build golden set + evaluate
python -m eval.run_eval gen-full --user-id <USER_UUID>   # generation: answer + judge
```

| Metric | Target | Result |
| --- | --- | --- |
| Recall@5 | ≥ 85% | _to be measured_ |
| Precision@5 | ≥ 70% | _to be measured_ |
| MRR | ≥ 0.75 | _to be measured_ |
| Answer groundedness | ≥ 90% | _to be measured_ |
| Hallucination rate | < 5% | _to be measured_ |

## Roadmap

- OCR for scanned and handwritten notes
- Click a citation to open the source document at the exact page
- Difficulty levels (easy, medium, hard) for generated questions
- Exam-date-aware revision planner
- Hindi, Marathi and other regional languages

The full product plan, design decisions and risks are in the [Product Requirements Document](docs/PRD.md).

## License

[MIT](LICENSE) © 2026 Kasim Lohar
