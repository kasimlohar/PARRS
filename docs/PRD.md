# PARRS — Product Requirements Document

**Personalized Academic Retrieval & Revision System**

| Field            | Value                           |
| ---------------- | ------------------------------- |
| Version          | 1.0                             |
| Status           | Draft — Engineering-Ready       |
| Author           | Kasim Lohar                     |
| Date             | 2026-02-28                      |
| Target Release   | Phase 1 MVP — Q2 2026           |

---

## 1. Executive Summary

### Problem Overview

College students preparing for exams juggle PDFs, PPTs, lab manuals, handwritten notes, and shared documents scattered across devices and platforms. Searching these materials is keyword-based, not concept-based. Revision is linear — students re-read entire files instead of extracting what matters. The result: wasted hours, missed concepts, cognitive overload, and exam anxiety.

### Solution Overview

PARRS is a **Retrieval-Augmented Generation (RAG)** system that converts a student's own uploaded study materials into a **searchable, contextual academic knowledge engine**. Students ask concept-based questions in natural language and receive accurate, cited, exam-format answers grounded exclusively in their uploaded content — not general internet knowledge.

### Target Users

Undergraduate engineering and science students (18–24) preparing for university semester exams, with moderate technical comfort (can use web apps, upload files, type queries).

### High-Level Product Vision

> One search box for everything you studied. Ask a question, get an answer — sourced from your own notes, in the exam format you need.

### Differentiation

| Competitor / Tool         | Limitation PARRS Solves                                                    |
| ------------------------- | -------------------------------------------------------------------------- |
| ChatGPT / Gemini          | Answers from general training data — not your syllabus. Hallucination risk |
| Google Drive search       | Keyword-only, no concept understanding, no answer generation               |
| Notion AI                 | Requires Notion-native content; no exam-format output                      |
| Quizlet                   | Manual flashcard creation; no RAG-based retrieval                          |
| University LMS (Moodle)   | Static file hosting; zero intelligent retrieval                            |

**PARRS is the only tool that retrieves from a student's own materials, generates exam-format answers, and cites exact sources — all in one system.**

---

## 2. Problem Definition

### Detailed Problem Statement

> During exam preparation, college students cannot efficiently retrieve and contextualize relevant concepts from their own academic materials due to fragmented storage, absence of concept-level search, lack of structured revision tools, and no personalized knowledge retrieval system.

### Current Student Workflow Pain Points

| Pain Point                    | Current Behavior                                                               | Time Waste Estimate       |
| ----------------------------- | ------------------------------------------------------------------------------ | ------------------------- |
| **Fragmented storage**        | Notes across Google Drive, WhatsApp, laptop folders, pen drives                | 15–30 min/session finding files |
| **Keyword-only search**       | Ctrl+F in PDFs — misses concept synonyms, paraphrased explanations             | 10–20 min/query           |
| **Linear revision**           | Re-reading 80-page PDF to find one 5-mark answer                               | 30–60 min/topic           |
| **No exam-format output**     | Student must mentally reformat content into 2-mark, 5-mark, MCQ style          | 15–25 min/question        |
| **Manual question creation**  | Students guess "what will come in the exam" instead of generating practice sets | Unpredictable             |

### Why Existing Tools Fail

1. **General-purpose LLMs** (ChatGPT, Gemini) generate answers from training data, not from the student's syllabus-specific content. This causes hallucinations and irrelevant answers.
2. **File search tools** (OS search, Drive) are keyword-based — they cannot understand "explain the difference between process and thread" as a concept query.
3. **Note-taking apps** (Notion, Obsidian) require users to manually organize everything first — the problem is that students don't have time to do this during exam prep.
4. **Flashcard tools** (Quizlet, Anki) require manual card creation — they don't generate questions from existing materials.

### Quantified Impact

- Average engineering student spends **3–5 hours per subject** just locating and reorganizing material before revision begins (self-reported surveys, Indian engineering colleges).
- With 6 subjects per semester, that's **18–30 hours wasted** on search-and-organize per exam cycle.
- PARRS targets reducing this to **< 2 hours total** through instant semantic retrieval.

### Risk of Not Solving This Problem

Students continue using ChatGPT for exam prep, receiving hallucinated answers not grounded in their syllabus. This creates a false sense of preparedness, leading to poor exam performance and erosion of trust in AI-assisted study tools.

---

## 3. Product Goals

### 3.1 Primary Goals (MVP)

| Goal                        | Target                  | Measurement Method                             |
| --------------------------- | ----------------------- | ---------------------------------------------- |
| **Retrieval relevance**     | ≥ 85% Recall@5          | Manual evaluation on 200 query-document pairs  |
| **Answer groundedness**     | ≥ 90% grounded in sources | LLM-as-judge + human spot-check               |
| **Hallucination rate**      | < 5% of generated tokens | LLM-as-judge against source chunks             |
| **Query-to-answer latency** | < 4 seconds (P95)       | Server-side timing logs                        |
| **Document ingestion time** | < 30 seconds for 50-page PDF | Backend processing logs                    |
| **Citation accuracy**       | 100% of answers cite ≥ 1 source chunk | Response validation middleware       |
| **Cost per user (infra)**   | < $0.02 per query       | Monthly infra cost / total queries             |
| **Uptime**                  | 99.5% monthly           | Health check monitoring                        |

### 3.2 Non-Goals (Scope Exclusions for MVP)

These are explicitly **out of scope** for V1 to prevent feature creep:

- ❌ AI agent that autonomously plans revision schedules
- ❌ Fine-tuning LLMs on academic data
- ❌ Auto-curriculum planner based on exam dates
- ❌ Collaborative/multi-user study rooms
- ❌ Mobile native app (iOS/Android)
- ❌ Institutional admin dashboard
- ❌ Handwritten OCR (deferred to V2 — high complexity, moderate ROI for MVP)
- ❌ Real-time collaborative document annotation
- ❌ Integration with university LMS (Moodle, Canvas)
- ❌ Adaptive learning / spaced repetition engine
- ❌ Voice-based query input
- ❌ Multi-language support (English-only for V1)

---

## 4. Target Users

### Primary Persona — "Exam-Prep Priya"

| Attribute             | Detail                                                      |
| --------------------- | ----------------------------------------------------------- |
| Age                   | 20                                                           |
| Education             | 3rd year B.E. Computer Science                              |
| Tech comfort          | Uses ChatGPT, Google Docs, WhatsApp daily                   |
| Pain                  | Has 200+ pages of PDFs per subject; spends 4 hours searching before actually studying |
| Behavior              | Studies 1–2 weeks before exams; needs quick, accurate answers |
| Success metric        | "I asked a question and got the exact answer from my notes in 3 seconds" |
| Usage frequency       | 15–30 queries/day during exam prep (2–3 weeks per semester)  |

### Secondary Persona — "Organized Raj"

| Attribute             | Detail                                                      |
| --------------------- | ----------------------------------------------------------- |
| Age                   | 21                                                           |
| Education             | Final year B.Tech                                            |
| Tech comfort          | Power user — uses Notion, GitHub, organizes notes well       |
| Pain                  | Wants to generate practice question papers from his materials |
| Behavior              | Uses the system throughout the semester, not just before exams |
| Success metric        | "I generated a 5-mark question set for Unit 3 from my notes" |
| Usage frequency       | 5–10 queries/week during the semester; 20+/day during exams  |

### Technical Comfort Assumption

Users can:
- Upload PDF/PPT files via a web interface
- Type natural-language questions
- Understand citation references ("Page 12, Slide 5")
- Use a modern browser (Chrome, Edge, Firefox — latest 2 versions)

Users **cannot** be expected to:
- Write prompts with specific syntax
- Understand embeddings, chunking, or vector search
- Configure any technical parameters

---

## 5. User Journey

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         PARRS User Journey                              │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  ①  UPLOAD MATERIAL                                                     │
│  └─ Student uploads PDFs/PPTs for a subject (e.g., "DBMS - Unit 3")    │
│  └─ Selects subject + semester from dropdown                            │
│  └─ Drag-and-drop or file picker                                       │
│                                                                         │
│  ②  SYSTEM INGESTION  (background, < 30s for 50-page PDF)              │
│  └─ Text extraction (PDF parser / PPT parser)                           │
│  └─ Chunking (512 tokens, 50-token overlap)                             │
│  └─ Metadata tagging (subject, unit, semester, page number)             │
│  └─ Embedding generation (BGE-M3 / OpenAI fallback)                    │
│  └─ Storage in Supabase pgvector                                        │
│  └─ Status: processing → indexed                                        │
│                                                                         │
│  ③  ASK QUESTION                                                        │
│  └─ Student types: "Explain normalization in 5-mark format"             │
│  └─ Selects answer mode: Normal | 2-Mark | 5-Mark | Long | MCQ | Summary│
│  └─ Optionally filters by subject                                       │
│                                                                         │
│  ④  RETRIEVE CONTEXT                                                    │
│  └─ Query → embedding                                                   │
│  └─ Vector search (cosine similarity, top-K=5)                          │
│  └─ Optional: hybrid search (BM25 + vector)                             │
│  └─ Reranking pass (if enabled)                                         │
│  └─ Return top 3–5 relevant chunks with metadata                        │
│                                                                         │
│  ⑤  GENERATE ANSWER                                                     │
│  └─ Chunks injected into structured prompt                              │
│  └─ LLM generates answer in selected exam format                        │
│  └─ Streaming response via SSE to frontend                              │
│  └─ Grounding enforcement: answer must reference retrieved chunks only   │
│                                                                         │
│  ⑥  REVIEW SOURCES                                                      │
│  └─ Citation panel shows: document name, page number, similarity score   │
│  └─ Student can verify answer against original source                    │
│  └─ Builds trust; reduces hallucination concern                          │
│                                                                         │
│  ⑦  ITERATE / GENERATE REVISION MATERIAL                                │
│  └─ Ask follow-up questions in same chat context                         │
│  └─ Switch mode: "Now give me MCQs on this topic"                        │
│  └─ Generate unit-wise question sets for practice                        │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### Friction Points & Mitigations

| Friction Point                         | Mitigation                                                                 |
| -------------------------------------- | -------------------------------------------------------------------------- |
| "I don't know what to ask"             | Dashboard shows recent queries and suggested topics from uploaded content   |
| "Is this answer from my notes?"        | Every answer shows citations with document name + page number              |
| "Upload takes too long"                | Progress bar with real-time status; background processing                  |
| "Answer doesn't match exam format"     | Six explicit answer modes (2-mark, 5-mark, MCQ, etc.) with structured prompts |
| "I have materials for multiple subjects" | Subject-level organization with semester tagging                          |

---

## 6. Functional Requirements

### 6.1 Content Ingestion

| Requirement              | Specification                                                                 |
| ------------------------ | ----------------------------------------------------------------------------- |
| **Supported formats**    | PDF (.pdf), PowerPoint (.pptx). V2: images (OCR), .docx                       |
| **Max file size**        | 50 MB per file                                                                |
| **PDF text extraction**  | `pdfplumber` (Python) — handles multi-column, tables, headers                 |
| **PPT text extraction**  | `python-pptx` — extracts text from slides, speaker notes                      |
| **OCR support**          | V2 scope. V1 assumes machine-readable text in uploaded files.                 |
| **Chunking strategy**    | Recursive character splitting with token-based sizing                         |
| **Chunk size**           | **512 tokens** (≈2,000 characters)                                            |
| **Chunk overlap**        | **50 tokens** (≈200 characters) — preserves context at boundaries             |
| **Metadata per chunk**   | `{ document_id, subject_id, semester, unit, page_number, chunk_index }`       |
| **Duplicate detection**  | SHA-256 hash of file content — skip re-ingestion if hash matches              |
| **Processing pipeline**  | Upload → Extract text → Chunk → Embed → Store → Mark as "indexed"            |
| **Error handling**       | If extraction fails: mark document as "failed", notify user, allow re-upload  |

**Chunking Rationale:** 512 tokens balances retrieval precision (smaller chunks = more specific matches) with generation context (chunks must contain enough information to generate a coherent answer). 50-token overlap ensures sentences split at boundaries still have context in adjacent chunks.

### 6.2 Embeddings

| Requirement               | Specification                                                                |
| ------------------------- | ---------------------------------------------------------------------------- |
| **Primary model**         | BGE-M3 (BAAI) — 63.0 MTEB score, multilingual, self-hostable                |
| **Fallback model**        | OpenAI `text-embedding-3-large` — 64.6 MTEB, 3072 dimensions                |
| **Embedding dimensions**  | 1024 (BGE-M3) or 3072 (OpenAI) — configurable per deployment                |
| **Storage**               | Supabase pgvector — `vector(1024)` column on `chunks` table                  |
| **Index type**            | IVFFlat initially (faster build); migrate to HNSW at > 500K chunks           |
| **Distance metric**       | Cosine similarity (`<=>` operator in pgvector)                               |
| **Re-embedding policy**   | Re-embed only on: (a) model upgrade, (b) chunking strategy change            |
| **Batch embedding**       | Process chunks in batches of 64 to optimize throughput                        |
| **Embedding cache**       | Query embeddings cached for 1 hour (Redis or in-memory) to reduce repeat cost |

**Model Choice Rationale:** BGE-M3 is open-source, self-hostable (zero per-token cost), and scores within 2.5% of OpenAI on MTEB benchmarks. For a cost-sensitive student product, this is the right default. OpenAI fallback exists for deployments where self-hosting is impractical.

### 6.3 Retrieval

| Requirement             | Specification                                                                  |
| ----------------------- | ------------------------------------------------------------------------------ |
| **Primary retrieval**   | Vector similarity search (cosine) via pgvector                                 |
| **Hybrid search**       | BM25 (keyword) + vector (semantic) — weighted combination. Default: 0.7 vector, 0.3 BM25 |
| **Top-K**               | Retrieve **K=10** candidates from vector search                                |
| **Reranking**           | Cross-encoder reranker (e.g., `bge-reranker-v2-m3`) on top-10 → return top-5  |
| **Subject filtering**   | If user selects a subject, filter retrieval to that subject's chunks only       |
| **Similarity threshold**| Discard chunks with cosine similarity < 0.65 — prevents low-relevance noise    |
| **Context window**      | Pass top-5 ranked chunks to LLM (≈2,500 tokens of context)                    |
| **Metadata return**     | Each retrieved chunk returns: `{ document_name, page_number, similarity_score, chunk_preview }` |

**Retrieval Pipeline:**
```
User Query
  → Embed query (BGE-M3)
  → pgvector: top-10 by cosine similarity (filtered by subject if selected)
  → BM25: top-10 by keyword match (same filter)
  → Reciprocal Rank Fusion (RRF) to merge ranked lists
  → Cross-encoder reranker: top-10 merged → top-5
  → Similarity threshold filter (drop < 0.65)
  → Return 3–5 grounded chunks + metadata
```

### 6.4 Generation

| Requirement                | Specification                                                                |
| -------------------------- | ---------------------------------------------------------------------------- |
| **Primary LLM**           | Groq (Llama 3.3 70B) — 471 tokens/sec, $0.20–$3/M tokens                    |
| **Fallback LLM**          | OpenAI GPT-4o or Anthropic Claude 3.5 Sonnet — for complex/long answers      |
| **Streaming**              | Server-Sent Events (SSE) via Vercel AI SDK `createUIMessageStream`           |
| **Grounding enforcement**  | System prompt explicitly instructs: "Answer ONLY based on the provided context. If the context does not contain the answer, say so." |
| **Citation requirement**   | Every generated answer must reference ≥ 1 source chunk. Citations appended as structured JSON after a `<!-- CITATIONS -->` delimiter. |
| **Max output tokens**      | 1,024 tokens (configurable per mode)                                         |
| **Temperature**            | 0.2 for factual modes (2-mark, 5-mark, long-answer); 0.5 for MCQ generation |

**Prompt Template (Core Structure):**

```
SYSTEM:
You are PARRS, an academic assistant. You answer questions ONLY using the
provided context from the student's uploaded study materials.

Rules:
1. Use ONLY the information in the provided context chunks.
2. If the context does not contain enough information, say:
   "I couldn't find enough information in your uploaded materials to answer this."
3. Always specify which document and page your answer comes from.
4. Format your answer according to the requested exam mode.
5. Never fabricate information not present in the context.

CONTEXT CHUNKS:
[Chunk 1 — from "{document_name}", page {page_number}]
{chunk_text}

[Chunk 2 — from "{document_name}", page {page_number}]
{chunk_text}

...

ANSWER MODE: {mode}
{mode_specific_instructions}

USER QUESTION:
{query}
```

**Mode-Specific Instructions:**

| Mode          | Instruction Injected into Prompt                                                        |
| ------------- | --------------------------------------------------------------------------------------- |
| `normal`      | "Provide a clear, detailed explanation. Use examples from the context if available."      |
| `2-mark`      | "Answer in 2–4 sentences. Be concise and definition-focused."                            |
| `5-mark`      | "Structure your answer with an introduction, 3–4 key points, and a conclusion. ~150–200 words." |
| `long-answer` | "Provide a comprehensive answer with introduction, detailed explanation, examples, diagrams described in text, and conclusion. ~300–500 words." |
| `mcq`         | "Generate 5 multiple-choice questions with 4 options each. Mark the correct answer. Include a brief explanation for each correct answer." |
| `summary`     | "Provide a concise summary of the topic covering all key points. Use bullet points. ~100–150 words." |

### 6.5 Question Generation Module

| Feature                  | Specification                                                                 |
| ------------------------ | ----------------------------------------------------------------------------- |
| **MCQ generation**       | 5 questions per request, 4 options each, correct answer marked, explanation included |
| **2-mark questions**     | Generate list of likely 2-mark questions from a topic/unit's chunks            |
| **5-mark questions**     | Generate structured questions requiring multi-point answers                     |
| **Long-answer questions**| Generate comprehensive questions suitable for 10+ mark exam sections           |
| **Topic scoping**        | User can specify unit or topic; retrieval filters accordingly                  |
| **Difficulty control**   | V1: single difficulty level. V2: easy/medium/hard tagging.                     |

### 6.6 Source Citation System

| Feature                   | Specification                                                                |
| ------------------------- | ---------------------------------------------------------------------------- |
| **Citation data**         | `{ documentName, pageNumber, similarityScore, chunkPreview }`                |
| **Display location**      | Collapsible citation panel below each assistant message                       |
| **Similarity score**      | Displayed as percentage (e.g., "92% match") — builds user trust              |
| **Chunk preview**         | First 150 characters of the source chunk — lets user verify without opening file |
| **Click-to-verify**       | V2: deep-link to the specific page in a document viewer                       |
| **No-source handling**    | If no chunks pass the 0.65 threshold, the system says "I couldn't find relevant information in your materials" instead of generating an ungrounded answer |

---

## 7. System Architecture

### Architecture Overview

```
┌────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT BROWSER                                │
│                                                                            │
│  Next.js 16 (App Router) + Tailwind CSS + ShadcnUI + Vercel AI SDK        │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐        │
│  │Dashboard │ │  Chat    │ │  Upload  │ │ Subjects │ │ Settings │        │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └──────────┘        │
│       │             │            │             │                            │
│       └─────────────┼────────────┼─────────────┘                           │
│                     │            │                                          │
│              SSE streaming   File upload                                   │
│              (AI SDK v6)     (multipart)                                   │
└─────────────────────┼────────────┼─────────────────────────────────────────┘
                      │            │
              ┌───────▼────────────▼───────┐
              │     Next.js API Routes      │
              │     /api/chat (SSE proxy)   │
              │     /api/* (REST proxy)     │
              └───────────┬────────────────┘
                          │ HTTP / REST
                          ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                         BACKEND — FastAPI (Python)                          │
│                                                                            │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        API Layer (FastAPI)                           │   │
│  │  POST /api/rag-query     — orchestrates retrieval + generation      │   │
│  │  POST /api/documents/upload — ingestion pipeline                    │   │
│  │  CRUD /api/subjects      — subject management                       │   │
│  │  GET  /api/dashboard/stats — aggregated metrics                     │   │
│  └──────────┬──────────────────────────┬───────────────────────────────┘   │
│             │                          │                                    │
│  ┌──────────▼──────────┐   ┌──────────▼──────────┐                        │
│  │  Ingestion Pipeline │   │   RAG Pipeline       │                        │
│  │  ┌────────────────┐ │   │  ┌────────────────┐  │                        │
│  │  │ PDF/PPT Parser │ │   │  │ Query Embedder │  │                        │
│  │  │ (pdfplumber,   │ │   │  │ (BGE-M3)       │  │                        │
│  │  │  python-pptx)  │ │   │  └───────┬────────┘  │                        │
│  │  └───────┬────────┘ │   │          │            │                        │
│  │  ┌───────▼────────┐ │   │  ┌───────▼────────┐  │                        │
│  │  │ Chunker        │ │   │  │ Vector Search  │  │                        │
│  │  │ (512 tok,      │ │   │  │ (pgvector)     │  │                        │
│  │  │  50 overlap)   │ │   │  └───────┬────────┘  │                        │
│  │  └───────┬────────┘ │   │  ┌───────▼────────┐  │                        │
│  │  ┌───────▼────────┐ │   │  │ BM25 Search    │  │                        │
│  │  │ Embedder       │ │   │  │ (hybrid)       │  │                        │
│  │  │ (BGE-M3)       │ │   │  └───────┬────────┘  │                        │
│  │  └───────┬────────┘ │   │  ┌───────▼────────┐  │                        │
│  │          │          │   │  │ RRF Merger +   │  │                        │
│  │          ▼          │   │  │ Reranker       │  │                        │
│  │   Store in pgvector │   │  └───────┬────────┘  │                        │
│  └─────────────────────┘   │          │            │                        │
│                            │  ┌───────▼────────┐  │                        │
│                            │  │ LLM Generator  │  │                        │
│                            │  │ (Groq / OpenAI)│  │                        │
│                            │  │ Streaming SSE  │  │                        │
│                            │  └────────────────┘  │                        │
│                            └──────────────────────┘                        │
│                                                                            │
└────────────────────────────────────┬───────────────────────────────────────┘
                                     │
                    ┌────────────────▼────────────────┐
                    │     SUPABASE (Postgres +        │
                    │     pgvector + Auth + Storage)   │
                    │                                  │
                    │  Tables: users, subjects,        │
                    │  documents, chunks, query_logs,  │
                    │  generated_outputs               │
                    │                                  │
                    │  pgvector index: IVFFlat/HNSW    │
                    │  File storage: Supabase Storage  │
                    │  Auth: Supabase Auth (JWT)       │
                    └──────────────────────────────────┘
```

### Layer Breakdown

| Layer            | Technology                  | Responsibility                                             | Deployment       |
| ---------------- | --------------------------- | ---------------------------------------------------------- | ---------------- |
| **Frontend**     | Next.js 16 + Tailwind + ShadcnUI + Vercel AI SDK v6 | UI rendering, SSE streaming, file upload, routing | Vercel (Edge)    |
| **API Gateway**  | Next.js API Routes          | Proxy to backend, SSE stream forwarding, BFF pattern        | Vercel (Serverless) |
| **Backend**      | FastAPI (Python 3.12+)      | RAG orchestration, ingestion pipeline, business logic       | Render           |
| **Orchestration**| LangChain / LlamaIndex     | Chunking, embedding, retrieval chain, prompt management     | Part of backend  |
| **Vector DB**    | Supabase pgvector           | Chunk storage, vector similarity search, hybrid search      | Supabase Cloud   |
| **Relational DB**| Supabase Postgres           | Users, subjects, documents, query logs                      | Supabase Cloud   |
| **Auth**         | Supabase Auth               | JWT-based authentication, multi-tenant row-level security   | Supabase Cloud   |
| **File Storage** | Supabase Storage            | Original uploaded files (PDFs, PPTs)                        | Supabase Cloud   |
| **LLM**         | Groq (primary) / OpenAI (fallback) | Answer generation, streaming                        | API              |
| **Embeddings**   | BGE-M3 (self-hosted) / OpenAI (fallback) | Query + chunk embeddings                     | Render (GPU) / API |
| **Monitoring**   | LangSmith + Prometheus      | RAG evaluation, latency tracking, error rates               | Cloud             |
| **CI/CD**        | GitHub Actions              | Automated testing, build, deploy                            | GitHub            |

### Why This Stack

| Decision                  | Rationale                                                                           |
| ------------------------- | ----------------------------------------------------------------------------------- |
| **Supabase over Pinecone** | Single platform for Postgres + vectors + auth + storage. Free tier. $25/mo base.   |
| **Groq over OpenAI**      | 471 tok/sec vs ~100 tok/sec. 30–50% cheaper. Llama 3.3 70B is sufficient for exam Q&A. |
| **BGE-M3 over OpenAI embeddings** | Self-hostable = $0 per-token cost. 63.0 vs 64.6 MTEB — negligible gap for academic text. |
| **FastAPI over Express**   | Python ML ecosystem (LangChain, pdfplumber, torch). Async. Auto-docs.             |
| **Next.js 16 over plain React** | SSR, API routes as BFF, streaming support, Vercel edge deployment.            |
| **Vercel + Render**       | Vercel for CDN-cached frontend (50ms edge). Render for persistent Python backend.   |

---

## 8. Data Model Design

### Entity-Relationship Overview

```
users ──────────< subjects ──────────< documents ──────────< chunks
  │                                        │                    │
  │                                        │                    │
  └────────────< query_logs                │              (embeddings
                     │                     │               stored as
                     └──< generated_outputs│               vector column)
                                           │
                                     (file stored in
                                      Supabase Storage)
```

### Table Definitions

#### `users`
| Column        | Type         | Constraints        | Notes                          |
| ------------- | ------------ | ------------------ | ------------------------------ |
| id            | UUID         | PK, default gen    | Supabase Auth user ID          |
| email         | VARCHAR(255) | UNIQUE, NOT NULL   |                                |
| name          | VARCHAR(255) |                    |                                |
| avatar_url    | TEXT         |                    |                                |
| created_at    | TIMESTAMPTZ  | DEFAULT now()      |                                |
| updated_at    | TIMESTAMPTZ  | DEFAULT now()      |                                |

#### `subjects`
| Column         | Type         | Constraints            | Notes                       |
| -------------- | ------------ | ---------------------- | --------------------------- |
| id             | UUID         | PK, default gen        |                             |
| user_id        | UUID         | FK → users.id, NOT NULL| RLS: user sees only their own |
| name           | VARCHAR(255) | NOT NULL               | e.g., "Database Management" |
| semester       | SMALLINT     | NOT NULL               | 1–8                         |
| document_count | INT          | DEFAULT 0              | Denormalized counter        |
| created_at     | TIMESTAMPTZ  | DEFAULT now()          |                             |
| updated_at     | TIMESTAMPTZ  | DEFAULT now()          |                             |

**Index:** `(user_id, semester)` — for filtering subjects by semester.

#### `documents`
| Column          | Type         | Constraints             | Notes                        |
| --------------- | ------------ | ----------------------- | ---------------------------- |
| id              | UUID         | PK, default gen         |                              |
| user_id         | UUID         | FK → users.id, NOT NULL |                              |
| subject_id      | UUID         | FK → subjects.id, NOT NULL |                           |
| name            | VARCHAR(500) | NOT NULL                | Original filename            |
| file_path       | TEXT         | NOT NULL                | Supabase Storage path        |
| file_hash       | CHAR(64)     | NOT NULL                | SHA-256 for dedup            |
| size_bytes      | BIGINT       | NOT NULL                |                              |
| page_count      | INT          |                         |                              |
| chunks_indexed  | INT          | DEFAULT 0               |                              |
| status          | VARCHAR(20)  | DEFAULT 'processing'    | processing \| indexed \| failed |
| error_message   | TEXT         |                         | Populated on failure         |
| uploaded_at     | TIMESTAMPTZ  | DEFAULT now()           |                              |

**Index:** `(user_id, subject_id)` — for listing documents per subject.  
**Unique:** `(user_id, file_hash)` — prevent duplicate uploads.

#### `chunks`
| Column          | Type           | Constraints             | Notes                       |
| --------------- | -------------- | ----------------------- | --------------------------- |
| id              | UUID           | PK, default gen         |                             |
| document_id     | UUID           | FK → documents.id, NOT NULL, ON DELETE CASCADE |       |
| user_id         | UUID           | FK → users.id, NOT NULL | For RLS                     |
| subject_id      | UUID           | FK → subjects.id, NOT NULL | For filtered retrieval   |
| content         | TEXT           | NOT NULL                | Raw chunk text              |
| embedding       | VECTOR(1024)   | NOT NULL                | BGE-M3 embedding            |
| chunk_index     | INT            | NOT NULL                | Order within document       |
| page_number     | INT            |                         | Source page in document      |
| token_count     | INT            |                         |                             |
| metadata        | JSONB          | DEFAULT '{}'            | Extensible (unit, topic)    |
| created_at      | TIMESTAMPTZ    | DEFAULT now()           |                             |

**Index:** `CREATE INDEX ON chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);`  
**Index:** `(user_id, subject_id)` — for filtered vector search.  
**Full-text:** `CREATE INDEX ON chunks USING gin (to_tsvector('english', content));` — for BM25 hybrid search.

#### `query_logs`
| Column         | Type         | Constraints             | Notes                       |
| -------------- | ------------ | ----------------------- | --------------------------- |
| id             | UUID         | PK, default gen         |                             |
| user_id        | UUID         | FK → users.id, NOT NULL |                             |
| subject_id     | UUID         | FK → subjects.id        | NULL if no subject filter   |
| query_text     | TEXT         | NOT NULL                |                             |
| mode           | VARCHAR(20)  | NOT NULL                | AnswerMode enum             |
| retrieved_chunk_ids | UUID[]  |                         | Array of chunk IDs used     |
| latency_ms     | INT          |                         | Total query-to-response     |
| created_at     | TIMESTAMPTZ  | DEFAULT now()           |                             |

#### `generated_outputs`
| Column         | Type         | Constraints             | Notes                       |
| -------------- | ------------ | ----------------------- | --------------------------- |
| id             | UUID         | PK, default gen         |                             |
| query_log_id   | UUID         | FK → query_logs.id, NOT NULL |                          |
| user_id        | UUID         | FK → users.id, NOT NULL |                             |
| content        | TEXT         | NOT NULL                | Full generated answer       |
| citations      | JSONB        | NOT NULL                | Array of citation objects   |
| model_used     | VARCHAR(50)  |                         | e.g., "llama-3.3-70b"      |
| tokens_used    | INT          |                         | Total tokens consumed       |
| grounded       | BOOLEAN      |                         | Post-eval flag              |
| created_at     | TIMESTAMPTZ  | DEFAULT now()           |                             |

### Row-Level Security (RLS)

All tables with `user_id` enforce RLS policies:

```sql
-- Example: subjects table
ALTER TABLE subjects ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can only access their own subjects"
  ON subjects FOR ALL
  USING (auth.uid() = user_id);
```

This ensures **complete multi-tenant isolation** — User A can never see, query, or retrieve User B's data. Applied to: `subjects`, `documents`, `chunks`, `query_logs`, `generated_outputs`.

---

## 9. Non-Functional Requirements

### Performance

| Metric                            | Target         | How Measured                            |
| --------------------------------- | -------------- | --------------------------------------- |
| Query-to-first-token (P50)       | < 1.5 seconds  | Server-side timing                      |
| Query-to-complete-answer (P95)   | < 4 seconds    | Client-side timing                      |
| Document ingestion (50-page PDF) | < 30 seconds   | Backend processing logs                 |
| Frontend page load (LCP)        | < 1.5 seconds  | Lighthouse / Web Vitals                 |
| Vector search latency            | < 200 ms       | pgvector query timing                   |
| Embedding generation (per chunk) | < 100 ms       | Batch processing logs                   |

### Scalability

| Dimension                 | V1 Target      | Scaling Path                                    |
| ------------------------- | -------------- | ----------------------------------------------- |
| Concurrent users          | 100            | Vercel auto-scales frontend; Render scales backend |
| Total chunks in DB        | 500K           | IVFFlat index. Migrate to HNSW at 500K+         |
| Documents per user        | 200            | Soft limit, configurable                         |
| Queries per day           | 10,000         | Groq rate limits: 30 RPM free tier, 6000 RPM paid |

### Cost Constraints

| Component            | Monthly Budget (10K users)  | Notes                                      |
| -------------------- | --------------------------- | ------------------------------------------ |
| Vercel (frontend)    | $20 (Pro plan)              | Generous free tier for < 100K page views   |
| Render (backend)     | $25–$85                     | Starter to Standard instance               |
| Supabase             | $25 (Pro plan)              | 8GB DB, 250GB storage, 500K auth users     |
| Groq API             | $50–$200                    | $0.20–$3/M tokens, depending on volume     |
| BGE-M3 hosting       | $0 (self-hosted on Render)  | CPU inference sufficient for embeddings     |
| **Total**            | **$120–$330/month**         | For up to 10K monthly active users         |

### Security

| Requirement                   | Implementation                                                     |
| ----------------------------- | ------------------------------------------------------------------ |
| Authentication                | Supabase Auth (email + OAuth) — JWT tokens                         |
| Authorization                 | Row-Level Security on all user-scoped tables                       |
| Multi-tenant isolation        | RLS policies: `auth.uid() = user_id` on every query                |
| Data at rest encryption       | Supabase encrypts Postgres at rest (AES-256)                       |
| Data in transit encryption    | HTTPS everywhere (Vercel + Render enforce TLS)                     |
| File access control           | Supabase Storage policies — user can only access own uploads       |
| API rate limiting             | FastAPI middleware: 60 requests/min per user                       |
| Input sanitization            | Parameterized queries (SQLAlchemy); no raw SQL from user input     |

### Privacy

| Requirement                            | Implementation                                               |
| -------------------------------------- | ------------------------------------------------------------ |
| Student data ownership                 | Users can delete all their data (subjects, documents, chunks) at any time |
| No training on user data               | User-uploaded content is never sent to model training. Groq/OpenAI API TOS confirm no training on API inputs. |
| Data residency                         | V1: Supabase + Render in US region. V2: configurable region. |
| GDPR-ready data export                 | V2: Export all user data as JSON/ZIP on request.             |

### Reliability

| Metric          | Target     | Strategy                                              |
| --------------- | ---------- | ----------------------------------------------------- |
| Uptime SLA      | 99.5%      | Vercel (99.99% edge), Render (99.95%), Supabase (99.95%) |
| Error rate      | < 1%       | Retry logic on LLM/embedding calls (3 retries, exponential backoff) |
| Data durability | 99.999%    | Supabase Postgres daily backups + WAL archiving       |
| Graceful degradation | Required | If LLM is down: show cached answers. If embeddings fail: fall back to BM25 keyword search. |

---

## 10. Evaluation Framework

### Retrieval Metrics

| Metric          | Definition                                          | Target   | Evaluation Method                              |
| --------------- | --------------------------------------------------- | -------- | ---------------------------------------------- |
| **Recall@5**    | % of relevant chunks in top-5 results               | ≥ 85%    | 200 hand-labeled query-chunk pairs              |
| **Precision@5** | % of top-5 results that are actually relevant        | ≥ 70%    | Same evaluation set                             |
| **MRR**         | Mean Reciprocal Rank — average 1/rank of first relevant result | ≥ 0.75 | Same evaluation set                |
| **Latency P95** | 95th percentile retrieval time                       | < 200 ms | Production logs                                 |

**Evaluation Set Construction:** Collect 200 real student queries across 4+ subjects. For each query, manually label the top-10 most relevant chunks as ground truth. Run retrieval pipeline and measure overlap. Re-evaluate after every retrieval pipeline change.

### Generation Metrics

| Metric                   | Definition                                       | Target  | Method                                        |
| ------------------------ | ------------------------------------------------ | ------- | --------------------------------------------- |
| **Groundedness score**   | % of claims in the answer traceable to a source chunk | ≥ 90% | LLM-as-judge (GPT-4o evaluator) + human spot-check |
| **Citation accuracy**    | % of cited sources that actually support the claim | ≥ 95% | Manual review on 50-query sample             |
| **Hallucination rate**   | % of generated sentences with no source support  | < 5%    | LLM-as-judge flagging                         |
| **Format compliance**    | % of answers matching requested exam format      | ≥ 95%   | Regex/structural checks + manual review       |

### User Metrics

| Metric                      | Target (3 months post-launch) | Measurement                          |
| --------------------------- | ----------------------------- | ------------------------------------ |
| **Time saved per session**  | > 60% reduction vs. manual search | User survey + session duration analytics |
| **Weekly Active Users**     | 500                           | Supabase Auth analytics              |
| **Query volume**            | 5,000 queries/week            | query_logs table                     |
| **Retention (Week 4)**      | 40%                           | Cohort analysis                      |
| **NPS**                     | > 40                          | In-app survey                        |
| **Exam-prep adoption**      | 70% of users upload ≥ 3 docs | documents table                      |

### Evaluation Cadence

| Activity                              | Frequency       |
| ------------------------------------- | --------------- |
| Retrieval metric evaluation (Recall@5) | Every 2 weeks  |
| Generation quality spot-check         | Weekly (20 random queries) |
| User satisfaction survey              | Monthly         |
| Cost-per-query tracking               | Weekly          |
| Latency percentile review             | Daily (automated alert if P95 > 5s) |

---

## 11. Risk Assessment

### Risk 1: Hallucination in Generated Answers

| Dimension     | Detail                                                                               |
| ------------- | ------------------------------------------------------------------------------------ |
| **Cause**     | LLM generates plausible text not supported by retrieved chunks. Especially likely when retrieval returns low-relevance results. |
| **Impact**    | **Critical** — Students study incorrect information, leading to exam failures and loss of trust in the product. |
| **Likelihood**| Medium (5–15% without mitigation)                                                    |
| **Mitigation**| 1. **Similarity threshold** (0.65) — discard low-relevance chunks before generation.<br>2. **Grounding prompt** — system instruction explicitly prohibits fabrication.<br>3. **No-source response** — if no chunks pass threshold, return "I couldn't find this in your materials."<br>4. **Citation enforcement** — every answer must cite ≥ 1 chunk; answers without citations are rejected and regenerated.<br>5. **LLM-as-judge** monitoring — flag and log answers with < 80% groundedness for human review. |
| **Residual**  | < 5% hallucination rate after all mitigations.                                        |

### Risk 2: Low-Quality Text Extraction

| Dimension     | Detail                                                                               |
| ------------- | ------------------------------------------------------------------------------------ |
| **Cause**     | Scanned PDFs, image-heavy slides, poorly formatted PPTs, or handwritten notes produce garbled text extraction. |
| **Impact**    | **High** — Bad chunks → bad embeddings → irrelevant retrieval → incorrect or empty answers. |
| **Likelihood**| Medium (30–40% of student documents have some extraction issues)                      |
| **Mitigation**| 1. **Extraction quality score** — after text extraction, measure character-to-noise ratio; flag documents with < 70% readable text.<br>2. **User notification** — show "Some pages had extraction issues" with specific page numbers.<br>3. **V2: OCR pipeline** — Tesseract + image preprocessing for scanned/handwritten content.<br>4. **Allow re-upload** — users can upload better-quality versions. |
| **Residual**  | Users informed of quality issues; clean documents work reliably.                      |

### Risk 3: Embedding Drift / Model Mismatch

| Dimension     | Detail                                                                               |
| ------------- | ------------------------------------------------------------------------------------ |
| **Cause**     | Embedding model is upgraded (BGE-M3 → BGE-M3-v2) but existing chunks retain old embeddings, breaking similarity search. |
| **Impact**    | **High** — Retrieval quality degrades silently across the entire database.            |
| **Likelihood**| Low (only on model upgrade)                                                          |
| **Mitigation**| 1. **Version tracking** — store `embedding_model_version` in chunks metadata.<br>2. **Re-embedding migration** — when model changes, batch re-embed all chunks (background job).<br>3. **Gradual rollout** — dual-index during migration; old index serves queries until re-embedding completes. |

### Risk 4: Scaling Bottlenecks

| Dimension     | Detail                                                                               |
| ------------- | ------------------------------------------------------------------------------------ |
| **Cause**     | Vector search slows as chunk count grows beyond IVFFlat's efficient range (> 500K). Embedding generation bottleneck during bulk uploads. |
| **Impact**    | **Medium** — Query latency exceeds 4s target; ingestion queue backs up.               |
| **Likelihood**| Medium (at 1,000+ active users with 200 docs each = 2M+ chunks)                     |
| **Mitigation**| 1. **HNSW migration** — switch index type at 500K chunks threshold.<br>2. **Async ingestion queue** — Celery/Redis queue decouples upload from embedding.<br>3. **Embedding batching** — process in batches of 64; GPU instance for high-volume periods.<br>4. **Pagination** — limit retrieval scope with subject/unit filters. |

### Risk 5: Cost Explosion

| Dimension     | Detail                                                                               |
| ------------- | ------------------------------------------------------------------------------------ |
| **Cause**     | Unexpectedly high query volume or users uploading massive documents (1000+ pages) driving LLM token costs. |
| **Impact**    | **Medium** — Monthly costs exceed budget, threatening product viability.               |
| **Likelihood**| Low-Medium                                                                           |
| **Mitigation**| 1. **Per-user query limits** — free tier: 50 queries/day; premium: 200/day.<br>2. **Token budget** — cap LLM input at 3,000 tokens (context) + 1,024 tokens (output).<br>3. **Groq as primary** — 30–50% cheaper than OpenAI.<br>4. **Caching** — cache identical queries (same query text + same chunks) for 1 hour.<br>5. **Cost alerts** — automated alert when daily spend exceeds 2x average. |

### Risk 6: Cold Start / Empty State Problem

| Dimension     | Detail                                                                               |
| ------------- | ------------------------------------------------------------------------------------ |
| **Cause**     | New users open the chat immediately without uploading any materials.                  |
| **Impact**    | **Medium** — First experience is an error or empty response, causing abandonment.     |
| **Likelihood**| High (most users explore before uploading)                                           |
| **Mitigation**| 1. **Onboarding flow** — prompt user to upload materials before first chat.<br>2. **Empty-state UI** — clearly explain "Upload your study materials first to start asking questions."<br>3. **Sample subject** — pre-load a demo subject with sample content so users can try the product immediately. |

---

## 12. MVP Scope

### What V1 Includes (Ship Date: End of Phase 1 + Phase 2)

| Feature                       | Status      | Priority |
| ----------------------------- | ----------- | -------- |
| PDF upload + text extraction  | Must-have   | P0       |
| PPT upload + text extraction  | Must-have   | P0       |
| Chunking (512 tokens, 50 overlap) | Must-have | P0      |
| BGE-M3 embedding generation   | Must-have   | P0       |
| Supabase pgvector storage     | Must-have   | P0       |
| Vector similarity search (cosine, top-K=10) | Must-have | P0 |
| Subject-based organization    | Must-have   | P0       |
| 6 answer modes (normal, 2-mark, 5-mark, long, MCQ, summary) | Must-have | P0 |
| Grounded LLM generation (Groq) | Must-have  | P0       |
| Streaming responses (SSE)     | Must-have   | P0       |
| Source citations per answer   | Must-have   | P0       |
| Supabase Auth (email login)   | Must-have   | P0       |
| Row-Level Security            | Must-have   | P0       |
| Dashboard with stats          | Should-have | P1       |
| Hybrid search (BM25 + vector) | Should-have | P1       |
| Cross-encoder reranking       | Should-have | P1       |
| Query logging                 | Should-have | P1       |
| Upload progress indicator     | Should-have | P1       |
| Document management (list, delete) | Should-have | P1    |

### What V1 Explicitly Excludes

- ❌ Handwritten OCR
- ❌ Mobile app
- ❌ Fine-tuned models
- ❌ AI revision planner / scheduler
- ❌ Collaborative features
- ❌ Institutional admin panel
- ❌ Multi-language support
- ❌ Voice input
- ❌ Spaced repetition engine
- ❌ Auto-curriculum mapping
- ❌ .docx / image file support (V2)
- ❌ Deep-link to specific page in document viewer (V2)
- ❌ Difficulty-level tagging on generated questions (V2)

---

## 13. Future Scope (Post-MVP)

These features are **validated ideas** for V2+ but are deliberately excluded from MVP to maintain focus on retrieval accuracy.

### V2 — Enhanced Intelligence (Post-Launch + 3 months)

| Feature                        | Description                                                                   |
| ------------------------------ | ----------------------------------------------------------------------------- |
| **Handwritten OCR**            | Tesseract + image preprocessing pipeline for scanned notes / notebook photos  |
| **Adaptive revision planner**  | AI-generated study schedule based on exam dates, topic difficulty, and coverage |
| **Difficulty-tagged questions**| MCQs and answers tagged as easy / medium / hard                               |
| **Document viewer + deep link**| Click a citation → open the original PDF at the exact page                    |
| **.docx support**              | Microsoft Word file extraction via `python-docx`                              |
| **OAuth providers**            | Google, GitHub login in addition to email                                     |

### V3 — Analytics & Social (Post-Launch + 6 months)

| Feature                        | Description                                                                   |
| ------------------------------ | ----------------------------------------------------------------------------- |
| **Performance analytics**      | Dashboard showing topics studied, questions attempted, weak areas             |
| **Collaborative study mode**   | Share a subject's knowledge base with study group members (read-only)         |
| **Export to PDF**              | Download generated question papers / summaries as formatted PDFs              |
| **Spaced repetition**         | Schedule re-testing based on Ebbinghaus forgetting curve                       |

### V4 — Platform (Post-Launch + 12 months)

| Feature                         | Description                                                                  |
| ------------------------------- | ---------------------------------------------------------------------------- |
| **AI tutor mode**               | Multi-turn conversational tutoring with Socratic questioning                 |
| **Mobile app (React Native)**   | Native iOS/Android with offline question bank caching                        |
| **Institutional dashboard**     | University admin view — track usage across departments, provision subjects    |
| **LMS integration**             | Auto-import from Moodle, Canvas, Google Classroom                            |
| **Multi-language support**      | Hindi, Marathi, and other regional language queries and answers               |

---

## 14. Milestones & Phases

### Phase 1 — Core RAG Foundation (Weeks 1–6)

| Week   | Deliverable                                                                | Owner       |
| ------ | -------------------------------------------------------------------------- | ----------- |
| 1–2    | FastAPI project setup, Supabase schema creation, auth integration          | Backend     |
| 1–2    | Next.js frontend connected to real backend (replace mock data layer)       | Frontend    |
| 3–4    | PDF/PPT ingestion pipeline: extract → chunk → embed → store in pgvector   | Backend     |
| 3–4    | Upload flow end-to-end: frontend → backend → Supabase Storage + pgvector  | Full-stack  |
| 5–6    | RAG query pipeline: embed query → vector search → LLM generation → stream | Backend     |
| 5–6    | Chat UI connected to real /api/rag-query endpoint with streaming           | Frontend    |
| 6      | Subject CRUD, document management, dashboard stats — all wired to real DB  | Full-stack  |

**Exit Criteria:** A user can upload a PDF, ask a question, and receive a streamed, cited answer grounded in that PDF. End-to-end latency < 5 seconds.

**Estimated Effort:** 120–150 engineering hours (1 full-stack developer).

### Phase 2 — Exam Generation & Quality (Weeks 7–10)

| Week   | Deliverable                                                                | Owner       |
| ------ | -------------------------------------------------------------------------- | ----------- |
| 7–8    | All 6 answer modes with mode-specific prompt templates                     | Backend     |
| 7–8    | Hybrid search (BM25 + vector + RRF fusion)                                | Backend     |
| 9      | Cross-encoder reranking integration                                        | Backend     |
| 9      | Query logging + dashboard analytics from real data                         | Full-stack  |
| 10     | Retrieval evaluation: measure Recall@5, Precision@5 on 200-query test set  | QA          |
| 10     | Generation evaluation: groundedness scoring, hallucination rate audit      | QA          |

**Exit Criteria:** All 6 modes working. Recall@5 ≥ 85%. Hallucination rate < 5%. Hybrid search demonstrably improves retrieval over vector-only.

**Estimated Effort:** 80–100 engineering hours.

### Phase 3 — Optimization & Production Hardening (Weeks 11–14)

| Week   | Deliverable                                                                | Owner       |
| ------ | -------------------------------------------------------------------------- | ----------- |
| 11     | Query caching layer (Redis)                                                | Backend     |
| 11     | Rate limiting, input validation, error handling hardening                   | Backend     |
| 12     | HNSW index migration script for pgvector                                   | Backend     |
| 12     | LangSmith monitoring integration + alerting                                | DevOps      |
| 13     | Performance testing: measure P95 latency under concurrent load              | QA          |
| 13     | Security audit: RLS policies, auth edge cases, file access controls         | Security    |
| 14     | CI/CD pipeline: GitHub Actions → Vercel (frontend) + Render (backend)      | DevOps      |
| 14     | Production deployment + DNS + monitoring                                    | DevOps      |

**Exit Criteria:** P95 latency < 4s. All RLS policies verified. CI/CD green. Monitoring dashboards live. Zero known security vulnerabilities.

**Estimated Effort:** 60–80 engineering hours.

### Phase 4 — Advanced Intelligence (Weeks 15–20, Post-MVP)

| Week   | Deliverable                                                                | Owner       |
| ------ | -------------------------------------------------------------------------- | ----------- |
| 15–16  | Handwritten OCR pipeline (Tesseract integration)                           | Backend     |
| 17–18  | Adaptive revision planner (exam-date-aware study scheduling)               | Backend     |
| 19–20  | Performance analytics dashboard (topics studied, weak areas)               | Frontend    |
| 19–20  | Collaborative study mode (shared subjects, read-only)                      | Full-stack  |

**Estimated Effort:** 100–120 engineering hours.

### Summary Timeline

```
Week:  1──2──3──4──5──6──7──8──9──10──11──12──13──14──15──16──17──18──19──20
       ├──── Phase 1 ────────────┤
       │  Core RAG Foundation     ├──── Phase 2 ────────┤
       │                          │  Exam Gen & Quality  ├──── Phase 3 ─────┤
       │                          │                      │  Optimization     ├── Phase 4 ──────┤
       │                          │                      │                   │  Advanced Intel  │
       ▼                          ▼                      ▼                   ▼                  ▼
    Project                   MVP Alpha              MVP Beta           Production         V2 Features
    Kickoff                                                              Launch
```

---

## 15. Open Questions

| #  | Question                                                                           | Impact     | Decision Needed By |
| -- | ---------------------------------------------------------------------------------- | ---------- | ------------------ |
| 1  | **Self-host BGE-M3 on Render GPU or use OpenAI embeddings?** Render GPU adds ~$50/mo but eliminates per-token embedding cost. Break-even at ~5M tokens/month. | Cost       | Phase 1, Week 2    |
| 2  | **Groq free tier rate limits (30 RPM) — sufficient for alpha testing?** May need paid tier ($0.20/M tokens) from day one if testing with multiple users. | Cost       | Phase 1, Week 1    |
| 3  | **Chunk size 512 vs. 256 tokens?** Smaller chunks = more precise retrieval but more chunks to search and less context per chunk. Need A/B testing on real academic content. | Retrieval Quality | Phase 2, Week 10 |
| 4  | **Supabase free tier vs. Pro ($25/mo) for MVP?** Free tier: 500MB DB, 1GB storage, 50K auth users. Likely sufficient for alpha but tight for beta. | Cost       | Phase 1, Week 1    |
| 5  | **Cross-encoder reranker — which model?** `bge-reranker-v2-m3` (open-source) vs. Cohere Rerank (API, $1/1K queries). Self-hosting saves cost but adds latency. | Quality / Cost | Phase 2, Week 9 |
| 6  | **How to handle multi-unit queries?** If a student asks about a topic spanning Unit 2 and Unit 3, should retrieval cross unit boundaries? Current design retrieves by subject (all units). | UX         | Phase 2, Week 7    |
| 7  | **Maximum documents per subject?** Need to define a practical limit to prevent vector index bloat. Proposed: 50 documents / 500 pages per subject. | Scalability | Phase 1, Week 3   |
| 8  | **Auth provider for MVP — email-only or include Google OAuth?** Google OAuth reduces signup friction but adds Supabase Auth configuration complexity. | UX         | Phase 1, Week 2    |
| 9  | **Should generated answers be persisted for later review?** Adds storage cost but enables "revision history" feature. `generated_outputs` table is designed for this. | UX / Cost  | Phase 1, Week 6    |
| 10 | **LangChain vs. LlamaIndex for orchestration?** LangChain is more flexible (agents, chains). LlamaIndex has better indexing primitives. Can use both, but adds complexity. | Architecture | Phase 1, Week 1 |

---

*This document is a living artifact. Update it as product decisions are made and engineering discoveries emerge. Every feature addition must be justified against the core metric: retrieval accuracy ≥ 85% Recall@5.*
