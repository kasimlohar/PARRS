/**
 * Mock data layer for development without a backend.
 *
 * All data is stored in-memory and resets on page refresh.
 * When the real backend is available, set NEXT_PUBLIC_BACKEND_API_URL
 * in .env.local and the API client in lib/api.ts will be used instead.
 */

import type {
  ApiResponse,
  DashboardStats,
  Subject,
  CreateSubjectPayload,
  Document,
  RecentQuery,
} from "@/types";

// ─── Seed Data ───────────────────────────────────────────────────────────────

let subjects: Subject[] = [
  {
    id: "sub-1",
    name: "Data Structures & Algorithms",
    semester: 3,
    documentCount: 4,
    createdAt: "2025-08-15T10:00:00Z",
    updatedAt: "2026-01-20T14:30:00Z",
  },
  {
    id: "sub-2",
    name: "Operating Systems",
    semester: 4,
    documentCount: 3,
    createdAt: "2025-09-01T08:00:00Z",
    updatedAt: "2026-02-10T09:15:00Z",
  },
  {
    id: "sub-3",
    name: "Database Management Systems",
    semester: 4,
    documentCount: 5,
    createdAt: "2025-09-10T12:00:00Z",
    updatedAt: "2026-02-25T11:45:00Z",
  },
  {
    id: "sub-4",
    name: "Computer Networks",
    semester: 5,
    documentCount: 2,
    createdAt: "2025-10-05T09:30:00Z",
    updatedAt: "2026-01-18T16:00:00Z",
  },
];

const recentQueries: RecentQuery[] = [
  {
    id: "q-1",
    query: "Explain the difference between BFS and DFS with examples",
    mode: "5-mark",
    subjectName: "Data Structures & Algorithms",
    createdAt: "2026-02-27T14:30:00Z",
  },
  {
    id: "q-2",
    query: "What is deadlock? Explain necessary conditions.",
    mode: "long-answer",
    subjectName: "Operating Systems",
    createdAt: "2026-02-27T11:15:00Z",
  },
  {
    id: "q-3",
    query: "Normalization forms in DBMS",
    mode: "summary",
    subjectName: "Database Management Systems",
    createdAt: "2026-02-26T16:45:00Z",
  },
  {
    id: "q-4",
    query: "Define TCP vs UDP",
    mode: "2-mark",
    subjectName: "Computer Networks",
    createdAt: "2026-02-26T10:00:00Z",
  },
];

let nextSubjectId = 5;

// ─── Helpers ─────────────────────────────────────────────────────────────────

function ok<T>(data: T): ApiResponse<T> {
  return { data, success: true };
}

function delay(ms: number = 300): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

// ─── Mock API Functions ──────────────────────────────────────────────────────

export async function mockFetchDashboardStats(): Promise<ApiResponse<DashboardStats>> {
  await delay();
  return ok<DashboardStats>({
    totalSubjects: subjects.length,
    totalDocuments: subjects.reduce((sum, s) => sum + s.documentCount, 0),
    totalChunksIndexed: 1247,
    recentQueries,
  });
}

export async function mockFetchSubjects(): Promise<ApiResponse<Subject[]>> {
  await delay();
  return ok([...subjects]);
}

export async function mockCreateSubject(
  payload: CreateSubjectPayload
): Promise<ApiResponse<Subject>> {
  await delay(400);
  const newSubject: Subject = {
    id: `sub-${nextSubjectId++}`,
    name: payload.name,
    semester: payload.semester,
    documentCount: 0,
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString(),
  };
  subjects = [...subjects, newSubject];
  return ok(newSubject);
}

export async function mockUploadDocument(
  file: File,
  subjectId: string,
  onProgress?: (progress: number) => void
): Promise<ApiResponse<Document>> {
  // Simulate upload progress
  for (let p = 0; p <= 100; p += 10) {
    await delay(150);
    onProgress?.(p);
  }

  const doc: Document = {
    id: `doc-${Date.now()}`,
    name: file.name,
    subjectId,
    size: file.size,
    pages: Math.floor(Math.random() * 40) + 5,
    chunksIndexed: Math.floor(Math.random() * 80) + 20,
    uploadedAt: new Date().toISOString(),
    status: "indexed",
  };

  // Bump document count for the subject
  subjects = subjects.map((s) =>
    s.id === subjectId
      ? { ...s, documentCount: s.documentCount + 1, updatedAt: new Date().toISOString() }
      : s
  );

  return ok(doc);
}

// ─── Mock Chat Responses ─────────────────────────────────────────────────────

const MOCK_RESPONSES: Record<string, string> = {
  normal: `Based on your study materials, here is a detailed explanation:

**Key Concepts:**

1. **Definition** — The topic you're asking about is fundamental to the subject area and covers several important principles.

2. **Core Mechanism** — The underlying process works through a systematic approach involving multiple stages of processing and evaluation.

3. **Applications** — This concept is widely applied in:
   - Academic examinations
   - Real-world problem solving
   - Research and development

> **Note:** For exam preparation, focus on understanding the underlying principles rather than memorizing definitions.

The relationship between these concepts forms the foundation for more advanced topics covered in later chapters.`,

  "2-mark": `**Answer:**

This refers to a fundamental concept that involves systematic organization and processing of information. It operates on the principle of structured data management to achieve efficient outcomes.

*Key points:* Definition + working principle.`,

  "5-mark": `**Answer (5 Marks):**

**1. Definition (1 mark)**
The concept refers to a structured approach for organizing and processing information systematically.

**2. Working Principle (1 mark)**
It operates through a multi-stage process involving input validation, transformation, and output generation.

**3. Key Characteristics (1 mark)**
- Efficiency in processing
- Scalability across datasets
- Reliability of outcomes

**4. Advantages (1 mark)**
This approach provides significant benefits including reduced complexity, improved performance, and better maintainability.

**5. Example/Application (1 mark)**
In practice, this is applied in areas such as database indexing, search optimization, and automated document processing.`,

  "long-answer": `# Comprehensive Answer

## 1. Introduction

The topic under discussion is a cornerstone of modern computing and academic study. Understanding its principles is essential for both theoretical knowledge and practical application.

## 2. Theoretical Background

The concept was first introduced as a solution to the growing need for efficient information processing. It builds upon several foundational theories:

- **Information Theory** — Establishes the mathematical framework
- **Systems Design** — Provides the architectural patterns
- **Algorithm Analysis** — Offers complexity guarantees

## 3. Detailed Working

The process operates in three primary phases:

### Phase 1: Input Processing
Data is first validated and normalized to ensure consistency. This stage handles format conversion and error detection.

### Phase 2: Core Processing
The main algorithm is applied here, utilizing optimized data structures to achieve the desired transformation. Time complexity is typically O(n log n) for most operations.

### Phase 3: Output Generation
Results are formatted and validated before being presented. This includes confidence scoring and source attribution.

## 4. Advantages & Limitations

| Aspect | Advantage | Limitation |
|--------|-----------|------------|
| Speed | Highly optimized | Memory-intensive |
| Accuracy | 95%+ in benchmarks | Edge cases exist |
| Scalability | Handles large datasets | Network-dependent |

## 5. Conclusion

This topic is frequently tested in examinations and understanding its complete lifecycle — from input to output — is crucial for scoring well.`,

  mcq: `## Generated MCQs

**Q1.** What is the primary purpose of the discussed concept?

- A) Data visualization
- **B) Systematic information processing** ✓
- C) Network communication
- D) Hardware management

---

**Q2.** Which data structure is most commonly associated with this approach?

- A) Stack
- B) Queue
- **C) Tree-based structure** ✓
- D) Simple array

---

**Q3.** What is the typical time complexity of the core operation?

- A) O(1)
- B) O(n)
- **C) O(n log n)** ✓
- D) O(n²)

---

**Q4.** Which of the following is NOT an advantage of this approach?

- A) Scalability
- B) Efficiency
- **C) Zero memory usage** ✓
- D) Reliability

---

**Q5.** In which phase does validation occur?

- **A) Input Processing** ✓
- B) Core Processing only
- C) Output Generation only
- D) None of the above`,

  summary: `## Topic Summary

**Core Idea:** A systematic approach to organizing, processing, and retrieving information efficiently.

**Key Points:**
- Operates through multi-phase processing (input → transform → output)
- Achieves O(n log n) complexity for standard operations
- Widely applied in search, indexing, and automated analysis
- Provides high accuracy (95%+) in benchmarked scenarios

**Exam Focus Areas:**
1. Definition and working principle
2. Phase-wise operation breakdown
3. Complexity analysis
4. Comparison with alternative approaches
5. Real-world applications

**Quick Revision:** Remember the three-phase model and be prepared to draw diagrams showing data flow between stages.`,
};

export function getMockChatResponse(mode: string): string {
  return MOCK_RESPONSES[mode] ?? MOCK_RESPONSES.normal;
}

export const MOCK_CITATIONS = [
  {
    documentName: "Chapter_5_Data_Structures.pdf",
    pageNumber: 23,
    similarityScore: 0.92,
    chunkPreview:
      "The systematic approach to organizing data involves multiple stages of processing, each designed to optimize specific aspects of information retrieval...",
  },
  {
    documentName: "Lecture_Notes_Week8.pdf",
    pageNumber: 7,
    similarityScore: 0.85,
    chunkPreview:
      "Key characteristics include efficiency, scalability, and reliability — forming the three pillars of effective information processing systems...",
  },
  {
    documentName: "Previous_Year_Paper_2025.pdf",
    pageNumber: 12,
    similarityScore: 0.78,
    chunkPreview:
      "Frequently asked: Explain the working principle with a diagram. Marks distribution typically covers definition (1), working (2), and application (2)...",
  },
];
