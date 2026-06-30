"use client";

import { useCallback, useState, useRef } from "react";
import {
  Upload,
  FileText,
  X,
  CheckCircle2,
  AlertCircle,
  Loader2,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import type { UploadProgress } from "@/types";

interface UploadDropzoneProps {
  onFilesSelected: (files: File[]) => void;
  acceptedTypes?: string;
  maxSizeMB?: number;
}

export function UploadDropzone({
  onFilesSelected,
  acceptedTypes = ".pdf,.docx,.doc,.txt,.pptx",
  maxSizeMB = 50,
}: UploadDropzoneProps) {
  const [isDragOver, setIsDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrop = useCallback(
    (e: React.DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setIsDragOver(false);

      const droppedFiles = Array.from(e.dataTransfer.files).filter(
        (file) => file.size <= maxSizeMB * 1024 * 1024
      );
      if (droppedFiles.length > 0) onFilesSelected(droppedFiles);
    },
    [onFilesSelected, maxSizeMB]
  );

  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const selectedFiles = e.target.files ? Array.from(e.target.files) : [];
      if (selectedFiles.length > 0) onFilesSelected(selectedFiles);
      if (inputRef.current) inputRef.current.value = "";
    },
    [onFilesSelected]
  );

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragOver(true);
      }}
      onDragLeave={() => setIsDragOver(false)}
      onDrop={handleDrop}
      onClick={() => inputRef.current?.click()}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
      }}
      aria-label="Upload files by clicking or dragging"
      className={cn(
        "group relative flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-12 text-center transition-all duration-200",
        isDragOver
          ? "border-primary bg-primary/5 shadow-lg"
          : "border-border/70 bg-muted/30 hover:border-primary/50 hover:bg-muted/50"
      )}
    >
      <div
        className={cn(
          "flex h-14 w-14 items-center justify-center rounded-2xl transition-colors",
          isDragOver ? "bg-primary/20" : "bg-muted"
        )}
      >
        <Upload
          className={cn(
            "h-6 w-6 transition-colors",
            isDragOver ? "text-primary" : "text-muted-foreground"
          )}
        />
      </div>

      <p className="mt-4 text-sm font-medium text-foreground">
        {isDragOver ? "Drop your files here" : "Drag & drop files here"}
      </p>
      <p className="mt-1 text-xs text-muted-foreground">
        or click to browse &middot; PDF, DOCX, TXT, PPTX &middot; Max {maxSizeMB}MB
      </p>

      <input
        ref={inputRef}
        type="file"
        accept={acceptedTypes}
        multiple
        className="hidden"
        onChange={handleChange}
        aria-hidden="true"
      />
    </div>
  );
}

// ─── File Preview List ───────────────────────────────────────────────────────

interface FilePreviewListProps {
  files: UploadProgress[];
  onRemove: (index: number) => void;
}

export function FilePreviewList({ files, onRemove }: FilePreviewListProps) {
  if (files.length === 0) return null;

  return (
    <div className="mt-4 space-y-2">
      {files.map((f, index) => (
        <div
          key={`${f.file.name}-${index}`}
          className="flex items-center gap-3 rounded-xl border border-border/60 bg-card p-3 transition-colors hover:bg-accent/30"
        >
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-muted">
            <FileText className="h-4 w-4 text-muted-foreground" />
          </div>

          <div className="flex-1 space-y-1 overflow-hidden">
            <p className="truncate text-sm font-medium text-foreground">
              {f.file.name}
            </p>

            {f.status === "processing" ? (
              <div className="flex items-center gap-2 text-xs text-muted-foreground">
                <Loader2 className="h-3 w-3 animate-spin" />
                <span>Extracting, chunking &amp; embedding...</span>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Progress value={f.progress} className="h-1.5 flex-1" />
                <span className="shrink-0 text-xs text-muted-foreground">
                  {f.progress}%
                </span>
              </div>
            )}

            {f.status === "error" && f.error && (
              <p className="truncate text-xs text-destructive">{f.error}</p>
            )}
          </div>

          <div className="flex items-center gap-1.5">
            {f.status === "complete" && (
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
            )}
            {f.status === "error" && (
              <AlertCircle className="h-4 w-4 text-destructive" />
            )}
            <Button
              variant="ghost"
              size="icon"
              className="h-7 w-7"
              onClick={() => onRemove(index)}
              aria-label={`Remove ${f.file.name}`}
              disabled={f.status === "uploading" || f.status === "processing"}
            >
              <X className="h-3.5 w-3.5" />
            </Button>
          </div>
        </div>
      ))}
    </div>
  );
}
