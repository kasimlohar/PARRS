"use client";

import { useState, useRef, useCallback } from "react";
import { SendHorizontal, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ANSWER_MODES } from "@/lib/constants";
import type { AnswerMode } from "@/types";

interface ChatInputProps {
  onSend: (message: string, mode: AnswerMode) => void;
  isLoading: boolean;
}

export function ChatInput({ onSend, isLoading }: ChatInputProps) {
  const [input, setInput] = useState("");
  const [mode, setMode] = useState<AnswerMode>("normal");
  const inputRef = useRef<HTMLInputElement>(null);

  const handleSubmit = useCallback(() => {
    const trimmed = input.trim();
    if (!trimmed || isLoading) return;
    onSend(trimmed, mode);
    setInput("");
    inputRef.current?.focus();
  }, [input, mode, isLoading, onSend]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div className="border-t border-border bg-card/80 backdrop-blur-md">
      <div className="mx-auto flex max-w-3xl flex-col gap-3 p-4">
        {/* Mode Selector */}
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-muted-foreground">
            Mode:
          </span>
          <Select
            value={mode}
            onValueChange={(val) => setMode(val as AnswerMode)}
          >
            <SelectTrigger className="h-8 w-auto min-w-[180px] rounded-lg border-border/60 text-xs">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {ANSWER_MODES.map((m) => (
                <SelectItem key={m.value} value={m.value}>
                  <div className="flex flex-col">
                    <span className="text-xs font-medium">{m.label}</span>
                  </div>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* Input + Send */}
        <div className="flex items-center gap-2">
          <Input
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask a question about your study materials..."
            disabled={isLoading}
            className="flex-1 rounded-xl border-border/60 bg-background text-sm placeholder:text-muted-foreground/60 focus-visible:ring-1 focus-visible:ring-primary/50"
            aria-label="Chat message input"
          />
          <Button
            onClick={handleSubmit}
            disabled={!input.trim() || isLoading}
            size="icon"
            className="h-10 w-10 shrink-0 rounded-xl"
            aria-label="Send message"
          >
            {isLoading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <SendHorizontal className="h-4 w-4" />
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
