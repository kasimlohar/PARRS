import type {
  ApiResponse,
  DashboardStats,
  Subject,
  CreateSubjectPayload,
  Document,
  PaginatedResponse,
} from "@/types";
import { getSupabaseBrowserClient } from "@/lib/supabase/client";

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_API_URL ?? "";

/**
 * Get the current Supabase access token (JWT) for API authorization.
 */
async function getToken(): Promise<string | null> {
  try {
    const sb = getSupabaseBrowserClient();
    const { data } = await sb.auth.getSession();
    return data.session?.access_token ?? null;
  } catch {
    return null;
  }
}

async function request<T>(
  endpoint: string,
  options?: RequestInit
): Promise<T> {
  const url = `${BACKEND_URL}${endpoint}`;
  const token = await getToken();

  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options?.headers as Record<string, string>),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(url, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const error = await res.text().catch(() => "Unknown error");
    throw new Error(`API Error ${res.status}: ${error}`);
  }

  return res.json() as Promise<T>;
}

// ─── Dashboard ───────────────────────────────────────────────────────────────

export async function fetchDashboardStats(): Promise<ApiResponse<DashboardStats>> {
  return request<ApiResponse<DashboardStats>>("/api/dashboard/stats");
}

// ─── Subjects ────────────────────────────────────────────────────────────────

export async function fetchSubjects(): Promise<ApiResponse<Subject[]>> {
  return request<ApiResponse<Subject[]>>("/api/subjects");
}

export async function createSubject(
  payload: CreateSubjectPayload
): Promise<ApiResponse<Subject>> {
  return request<ApiResponse<Subject>>("/api/subjects", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function deleteSubject(id: string): Promise<ApiResponse<null>> {
  return request<ApiResponse<null>>(`/api/subjects/${id}`, {
    method: "DELETE",
  });
}

// ─── Documents ───────────────────────────────────────────────────────────────

export async function fetchDocuments(
  subjectId?: string
): Promise<ApiResponse<Document[]>> {
  const query = subjectId ? `?subjectId=${subjectId}` : "";
  return request<ApiResponse<Document[]>>(`/api/documents${query}`);
}

export async function uploadDocument(
  file: File,
  subjectId: string,
  onProgress?: (progress: number) => void
): Promise<ApiResponse<Document>> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("subjectId", subjectId);

  const token = await getToken();

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${BACKEND_URL}/api/documents/upload`);

    // Set auth header
    if (token) {
      xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    }

    xhr.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable && onProgress) {
        const percent = Math.round((event.loaded / event.total) * 100);
        onProgress(percent);
      }
    });

    xhr.addEventListener("load", () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(JSON.parse(xhr.responseText) as ApiResponse<Document>);
      } else {
        reject(new Error(`Upload failed with status ${xhr.status}`));
      }
    });

    xhr.addEventListener("error", () => reject(new Error("Upload failed")));
    xhr.send(formData);
  });
}

// ─── Paginated Queries ──────────────────────────────────────────────────────

export async function fetchPaginatedDocuments(
  page: number,
  pageSize: number,
  subjectId?: string
): Promise<PaginatedResponse<Document>> {
  const params = new URLSearchParams({
    page: page.toString(),
    pageSize: pageSize.toString(),
  });
  if (subjectId) params.set("subjectId", subjectId);
  return request<PaginatedResponse<Document>>(
    `/api/documents?${params.toString()}`
  );
}
