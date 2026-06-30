"use client";

import { useState, useEffect } from "react";
import { ChatWindow } from "@/components/ChatWindow";
import { fetchSubjects } from "@/lib/api";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { BookOpen, RotateCcw } from "lucide-react";
import type { Subject } from "@/types";

export default function ChatPage() {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [selectedSubjectId, setSelectedSubjectId] = useState<string | null>(null);
  const [chatKey, setChatKey] = useState(0);

  useEffect(() => {
    fetchSubjects()
      .then((res) => {
        if (res.success && res.data) setSubjects(res.data);
      })
      .catch(() => {});
  }, []);

  const selectedSubject = subjects.find((s) => s.id === selectedSubjectId);

  return (
    <div className="flex h-[calc(100vh-3.5rem)] flex-col">
      {/* Chat Header */}
      <div className="flex items-center justify-between border-b border-border bg-card/60 px-4 py-2.5 backdrop-blur-sm">
        <div className="flex items-center gap-3">
          <BookOpen className="h-4 w-4 text-muted-foreground" />
          <Select
            value={selectedSubjectId ?? "all"}
            onValueChange={(val) =>
              setSelectedSubjectId(val === "all" ? null : val)
            }
          >
            <SelectTrigger className="h-8 w-auto min-w-[200px] rounded-lg border-border/60 text-xs">
              <SelectValue placeholder="All subjects" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Subjects</SelectItem>
              {subjects.map((s) => (
                <SelectItem key={s.id} value={s.id}>
                  {s.name}
                  {s.documentCount > 0 && (
                    <span className="ml-1.5 text-muted-foreground">
                      ({s.documentCount} doc{s.documentCount !== 1 ? "s" : ""})
                    </span>
                  )}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {selectedSubject && (
            <span className="text-xs text-muted-foreground">
              Sem {selectedSubject.semester}
            </span>
          )}
        </div>

        <Button
          variant="ghost"
          size="sm"
          className="h-8 gap-1.5 text-xs text-muted-foreground"
          onClick={() => setChatKey((k) => k + 1)}
        >
          <RotateCcw className="h-3.5 w-3.5" />
          New Chat
        </Button>
      </div>

      {/* Chat Window */}
      <ChatWindow
        key={chatKey}
        subjectId={selectedSubjectId}
      />
    </div>
  );
}
