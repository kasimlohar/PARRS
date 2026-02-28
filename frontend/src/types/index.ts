// ─── Chat ────────────────────────────────────────────────────────────────────

export type AnswerMode =
  | "normal"
  | "2-mark"
  | "5-mark"
  | "long-answer"
  | "mcq"
  | "summary";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  mode?: AnswerMode;
  createdAt?: Date;
}

export interface Citation {
  documentName: string;
  pageNumber: number;
  similarityScore: number;
  chunkPreview?: string;
}

// ─── Subjects ────────────────────────────────────────────────────────────────

export interface Subject {
  id: string;
  name: string;
  semester: number;
  documentCount: number;
  createdAt: string;
  updatedAt: string;
}

export interface CreateSubjectPayload {
  name: string;
  semester: number;
}

// ─── Documents ───────────────────────────────────────────────────────────────

export interface Document {
  id: string;
  name: string;
  subjectId: string;
  filePath: string;
  sizeBytes: number;
  pageCount: number | null;
  chunksIndexed: number;
  uploadedAt: string;
  status: "processing" | "indexed" | "failed";
  errorMessage?: string | null;
}

export interface UploadProgress {
  file: File;
  progress: number;
  status: "pending" | "uploading" | "processing" | "complete" | "error";
  error?: string;
}

// ─── Dashboard ───────────────────────────────────────────────────────────────

export interface DashboardStats {
  totalSubjects: number;
  totalDocuments: number;
  totalChunksIndexed: number;
  recentQueries: RecentQuery[];
}

export interface RecentQuery {
  id: string;
  query: string;
  mode: AnswerMode;
  subjectName: string;
  createdAt: string;
}

// ─── API ─────────────────────────────────────────────────────────────────────

export interface ApiResponse<T> {
  data: T;
  success: boolean;
  message?: string;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  pageSize: number;
  hasMore: boolean;
}
