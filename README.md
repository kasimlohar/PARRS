# 🎓 PARRS — Personalized Academic Retrieval & Revision System

A RAG-based academic assistant where students upload study materials, ask semantic questions, and get source-cited, exam-format answers.

## Project Structure

```
PARRS/
├── frontend/          # Next.js 16 + TypeScript + Tailwind + ShadcnUI
├── backend/           # FastAPI + Python (RAG pipeline)
├── supabase/          # Database migrations (pgvector)
├── docs/              # PRD and documentation
├── scripts/           # Utility scripts
└── .github/workflows/ # CI/CD pipelines
```

## Quick Start

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

### Backend

```bash
cd backend
python -m venv .venv
.\venv\Scripts\python.exe -m
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API at [http://localhost:8000/docs](http://localhost:8000/docs)

## Tech Stack

| Layer       | Technology                          |
| ----------- | ----------------------------------- |
| Frontend    | Next.js 16, TypeScript, Tailwind, ShadcnUI, Vercel AI SDK |
| Backend     | FastAPI, Python 3.12                |
| Database    | Supabase (PostgreSQL + pgvector)    |
| Embeddings  | OpenAI text-embedding-3-small      |
| LLM         | Groq (Llama 3.3 70B)               |
| Deployment  | Vercel (frontend) + Render (backend)|

## Documentation

- [Product Requirements Document](docs/PRD.md)

## License

MIT