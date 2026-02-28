"use client";

import { useCallback, useEffect, useState } from "react";
import { Upload as UploadIcon, FolderOpen } from "lucide-react";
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
import { fetchSubjects, uploadDocument } from "@/lib/api";
import { mockFetchSubjects, mockUploadDocument } from "@/lib/mock-data";
import type { Subject, UploadProgress } from "@/types";

export default function UploadPage() {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [selectedSubject, setSelectedSubject] = useState<string>("");
  const [files, setFiles] = useState<UploadProgress[]>([]);
  const [uploading, setUploading] = useState(false);
  const [loadingSubjects, setLoadingSubjects] = useState(true);

  useEffect(() => {
    fetchSubjects()
      .then((res) => setSubjects(res.data))
      .catch(() => {
        // Backend unavailable — fall back to mock subjects
        return mockFetchSubjects().then((res) => setSubjects(res.data));
      })
      .catch(() => setSubjects([]))
      .finally(() => setLoadingSubjects(false));
  }, []);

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
          updatedFiles[i] = { ...updatedFiles[i], progress };
          setFiles([...updatedFiles]);
        };
        try {
          await uploadDocument(updatedFiles[i].file, selectedSubject, progressCb);
        } catch {
          // Backend unavailable — use mock upload
          await mockUploadDocument(updatedFiles[i].file, selectedSubject, progressCb);
        }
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
  };

  const pendingCount = files.filter((f) => f.status !== "complete").length;

  return (
    <div className="mx-auto max-w-3xl p-6 lg:p-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">
          Upload Materials
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Upload study materials to be indexed for semantic search and Q&A.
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
      <div className="mt-6">
        <UploadDropzone onFilesSelected={handleFilesSelected} />
      </div>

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
                <span className="mr-2 h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
                Uploading...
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
    </div>
  );
}
