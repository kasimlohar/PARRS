"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Upload as UploadIcon,
  FolderOpen,
  FileText,
  Trash2,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Database,
} from "lucide-react";
import { UploadDropzone, FilePreviewList } from "@/components/UploadDropzone";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import {
  fetchSubjects,
  fetchDocuments,
  uploadDocument,
  deleteDocument,
} from "@/lib/api";
import type { Subject, Document, UploadProgress } from "@/types";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default function UploadPage() {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [selectedSubject, setSelectedSubject] = useState<string>("");
  const [files, setFiles] = useState<UploadProgress[]>([]);
  const [uploading, setUploading] = useState(false);
  const [loadingSubjects, setLoadingSubjects] = useState(true);

  // Existing documents for the selected subject
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loadingDocs, setLoadingDocs] = useState(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  // Load subjects on mount
  useEffect(() => {
    fetchSubjects()
      .then((res) => setSubjects(res.data))
      .catch(() => setSubjects([]))
      .finally(() => setLoadingSubjects(false));
  }, []);

  // Load documents when subject changes
  const loadDocuments = useCallback((subjectId: string) => {
    if (!subjectId) {
      setDocuments([]);
      return;
    }
    setLoadingDocs(true);
    fetchDocuments(subjectId)
      .then((res) => setDocuments(res.data ?? []))
      .catch(() => setDocuments([]))
      .finally(() => setLoadingDocs(false));
  }, []);

  useEffect(() => {
    loadDocuments(selectedSubject);
  }, [selectedSubject, loadDocuments]);

  const handleFilesSelected = useCallback((selected: File[]) => {
    const newFiles: UploadProgress[] = selected.map((file) => ({
      file,
      progress: 0,
      status: "pending" as const,
    }));
    setFiles((prev) => [...prev, ...newFiles]);
  }, []);

  const handleRemove = useCallback((index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  }, []);

  const handleUploadAll = async () => {
    if (!selectedSubject || files.length === 0) return;

    setUploading(true);

    const updatedFiles = [...files];

    for (let i = 0; i < updatedFiles.length; i++) {
      if (updatedFiles[i].status === "complete") continue;

      updatedFiles[i] = { ...updatedFiles[i], status: "uploading", progress: 0 };
      setFiles([...updatedFiles]);

      try {
        const progressCb = (progress: number) => {
          // After upload completes (100%), show "processing" while backend runs embedding
          updatedFiles[i] = {
            ...updatedFiles[i],
            progress,
            status: progress >= 100 ? "processing" : "uploading",
          };
          setFiles([...updatedFiles]);
        };
        await uploadDocument(updatedFiles[i].file, selectedSubject, progressCb);
        updatedFiles[i] = { ...updatedFiles[i], status: "complete", progress: 100 };
      } catch (err) {
        updatedFiles[i] = {
          ...updatedFiles[i],
          status: "error",
          error: err instanceof Error ? err.message : "Upload failed",
        };
      }
      setFiles([...updatedFiles]);
    }

    setUploading(false);
    // Refresh documents list to show newly uploaded files
    loadDocuments(selectedSubject);
  };

  const handleDeleteDocument = async (docId: string) => {
    setDeletingId(docId);
    try {
      await deleteDocument(docId);
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
    } catch {
      // silently fail — could show toast
    } finally {
      setDeletingId(null);
    }
  };

  const pendingCount = files.filter(
    (f) => f.status !== "complete"
  ).length;

  return (
    <div className="mx-auto max-w-3xl p-6 lg:p-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">
          Upload Materials
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Upload study materials to be indexed for semantic search and Q&amp;A.
        </p>
      </div>

      {/* Subject Selector */}
      <div className="mt-6">
        <label className="mb-2 block text-sm font-medium text-foreground">
          Select Subject
        </label>
        {loadingSubjects ? (
          <Skeleton className="h-10 w-full rounded-xl" />
        ) : subjects.length === 0 ? (
          <div className="flex items-center gap-2 rounded-xl border border-border/60 bg-muted/30 p-4">
            <FolderOpen className="h-4 w-4 text-muted-foreground" />
            <p className="text-sm text-muted-foreground">
              No subjects found. Create a subject first in the Subjects tab.
            </p>
          </div>
        ) : (
          <Select value={selectedSubject} onValueChange={setSelectedSubject}>
            <SelectTrigger className="w-full rounded-xl">
              <SelectValue placeholder="Choose a subject..." />
            </SelectTrigger>
            <SelectContent>
              {subjects.map((s) => (
                <SelectItem key={s.id} value={s.id}>
                  {s.name} — Semester {s.semester}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        )}
      </div>

      {/* Dropzone */}
      {selectedSubject && (
        <div className="mt-6">
          <UploadDropzone onFilesSelected={handleFilesSelected} />
        </div>
      )}

      {/* File List */}
      <FilePreviewList files={files} onRemove={handleRemove} />

      {/* Upload Button */}
      {files.length > 0 && (
        <div className="mt-6 flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            {pendingCount} file{pendingCount !== 1 ? "s" : ""} ready to upload
          </p>
          <Button
            onClick={handleUploadAll}
            disabled={uploading || !selectedSubject || pendingCount === 0}
            className="rounded-xl px-6"
          >
            {uploading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Processing...
              </>
            ) : (
              <>
                <UploadIcon className="mr-2 h-4 w-4" />
                Upload All
              </>
            )}
          </Button>
        </div>
      )}

      {/* ── Existing Documents ─────────────────────────────────────────────── */}
      {selectedSubject && (
        <div className="mt-10">
          <h2 className="flex items-center gap-2 text-base font-semibold text-foreground">
            <Database className="h-4 w-4 text-muted-foreground" />
            Indexed Documents
          </h2>

          {loadingDocs ? (
            <div className="mt-4 space-y-2">
              {Array.from({ length: 3 }).map((_, i) => (
                <Skeleton key={i} className="h-16 w-full rounded-xl" />
              ))}
            </div>
          ) : documents.length === 0 ? (
            <p className="mt-4 text-sm text-muted-foreground">
              No documents uploaded for this subject yet.
            </p>
          ) : (
            <div className="mt-4 space-y-2">
              {documents.map((doc) => (
                <div
                  key={doc.id}
                  className="flex items-center gap-3 rounded-xl border border-border/60 bg-card p-3 transition-colors hover:bg-accent/30"
                >
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-muted">
                    <FileText className="h-4 w-4 text-muted-foreground" />
                  </div>

                  <div className="flex-1 min-w-0">
                    <p className="truncate text-sm font-medium text-foreground">
                      {doc.name}
                    </p>
                    <div className="flex items-center gap-2 text-xs text-muted-foreground">
                      <span>{formatBytes(doc.sizeBytes)}</span>
                      {doc.pageCount != null && (
                        <>
                          <span>&middot;</span>
                          <span>{doc.pageCount} page{doc.pageCount !== 1 ? "s" : ""}</span>
                        </>
                      )}
                      {doc.chunksIndexed > 0 && (
                        <>
                          <span>&middot;</span>
                          <span>{doc.chunksIndexed} chunks</span>
                        </>
                      )}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <StatusBadge status={doc.status} error={doc.errorMessage} />
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 text-muted-foreground hover:text-destructive"
                      onClick={() => handleDeleteDocument(doc.id)}
                      disabled={deletingId === doc.id}
                      aria-label={`Delete ${doc.name}`}
                    >
                      {deletingId === doc.id ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Trash2 className="h-3.5 w-3.5" />
                      )}
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function StatusBadge({
  status,
  error,
}: {
  status: string;
  error?: string | null;
}) {
  switch (status) {
    case "indexed":
      return (
        <Badge
          variant="secondary"
          className="gap-1 bg-emerald-500/10 text-emerald-600 hover:bg-emerald-500/10"
        >
          <CheckCircle2 className="h-3 w-3" />
          Indexed
        </Badge>
      );
    case "processing":
      return (
        <Badge variant="secondary" className="gap-1">
          <Loader2 className="h-3 w-3 animate-spin" />
          Processing
        </Badge>
      );
    case "failed":
      return (
        <Badge
          variant="secondary"
          className="gap-1 bg-destructive/10 text-destructive hover:bg-destructive/10"
          title={error ?? "Processing failed"}
        >
          <AlertCircle className="h-3 w-3" />
          Failed
        </Badge>
      );
    default:
      return null;
  }
}
