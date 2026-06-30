"use client";

import { useState } from "react";
import { ChevronDown, ChevronUp, FileText, ExternalLink } from "lucide-react";
import { cn } from "@/lib/utils";
import type { Citation } from "@/types";

interface CitationPanelProps {
  citations: Citation[];
}

export function CitationPanel({ citations }: CitationPanelProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  if (citations.length === 0) return null;

  return (
    <div className="mt-3 rounded-xl border border-border/60 bg-muted/30">
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="flex w-full items-center justify-between px-4 py-2.5 text-left transition-colors hover:bg-muted/60"
        aria-expanded={isExpanded}
        aria-controls="citation-list"
      >
        <div className="flex items-center gap-2">
          <FileText className="h-3.5 w-3.5 text-muted-foreground" />
          <span className="text-xs font-medium text-muted-foreground">
            Sources Used ({citations.length})
          </span>
        </div>
        {isExpanded ? (
          <ChevronUp className="h-3.5 w-3.5 text-muted-foreground" />
        ) : (
          <ChevronDown className="h-3.5 w-3.5 text-muted-foreground" />
        )}
      </button>

      {isExpanded && (
        <div id="citation-list" className="border-t border-border/40 px-4 py-3">
          <div className="space-y-2">
            {citations.map((citation, index) => (
              <div
                key={`${citation.documentName}-${citation.pageNumber}-${index}`}
                className="flex items-start gap-3 rounded-lg border border-border/40 bg-card p-3 transition-colors hover:border-border"
              >
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-primary/10 text-xs font-semibold text-primary">
                  {index + 1}
                </div>
                <div className="flex-1 space-y-0.5 overflow-hidden">
                  <div className="flex items-center gap-1.5">
                    <p className="truncate text-sm font-medium text-foreground">
                      {citation.documentName}
                    </p>
                    <ExternalLink className="h-3 w-3 shrink-0 text-muted-foreground" />
                  </div>
                  <p className="text-xs text-muted-foreground">
                    {citation.pageNumber != null && citation.pageNumber > 0
                      ? `Page ${citation.pageNumber} · `
                      : ""}
                    Relevance:{" "}
                    <span
                      className={cn(
                        "font-medium",
                        citation.similarityScore >= 0.8
                          ? "text-emerald-600"
                          : citation.similarityScore >= 0.6
                            ? "text-amber-600"
                            : citation.similarityScore >= 0.01
                              ? "text-emerald-600"
                              : "text-muted-foreground"
                      )}
                    >
                      {citation.similarityScore >= 0.1
                        ? `${(citation.similarityScore * 100).toFixed(1)}%`
                        : "High"}
                    </span>
                  </p>
                  {citation.chunkPreview && (
                    <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-muted-foreground">
                      {citation.chunkPreview}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
