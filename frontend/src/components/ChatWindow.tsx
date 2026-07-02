"use client";

import { useEffect, useRef, useMemo } from "react";
import { useChat } from "@ai-sdk/react";
import { DefaultChatTransport } from "ai";
import { MessageBubble } from "@/components/MessageBubble";
import { ChatInput } from "@/components/ChatInput";
import { ScrollArea } from "@/components/ui/scroll-area";
import { MessageSquare } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import type { AnswerMode, Citation } from "@/types";

/**
 * Extract text content from message parts (AI SDK v6 UIMessage format).
 */
function getTextFromParts(parts: Array<{ type: string; text?: string }>): string {
  return parts
    .filter((p): p is { type: "text"; text: string } => p.type === "text" && typeof p.text === "string")
    .map((p) => p.text)
    .join("");
}

/**
 * Parse citations from the streamed response.
 * The API route embeds citations as a JSON block
 * at the end of the response with the delimiter `<!-- CITATIONS -->`.
 */
function parseCitations(content: string): {
  text: string;
  citations: Citation[];
} {
  const delimiter = "<!-- CITATIONS -->";
  const idx = content.indexOf(delimiter);

  if (idx !== -1) {
    const text = content.substring(0, idx).trim();
    const jsonStr = content.substring(idx + delimiter.length).trim();
    try {
      const citations = JSON.parse(jsonStr) as Citation[];
      return { text, citations };
    } catch {
      return { text, citations: [] };
    }
  }

  // Fallback: if the delimiter is missing (e.g. transport processing quirk),
  // try to extract trailing JSON citations block with a regex
  const jsonMatch = content.match(
    /\n\s*\{("citations"\s*:)\s*\[/,
  );
  if (jsonMatch?.index != null) {
    const before = content.slice(0, jsonMatch.index).trim();
    const tail = content.slice(jsonMatch.index).trim();
    try {
      const parsed = JSON.parse(tail) as { citations?: Citation[] };
      if (Array.isArray(parsed.citations)) {
        return { text: before, citations: parsed.citations };
      }
    } catch {
      // fall through
    }
  }

  return { text: content, citations: [] };
}

interface ChatWindowProps {
  subjectId?: string | null;
}

export function ChatWindow({ subjectId }: ChatWindowProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const { getAccessToken } = useAuth();

  const transport = useMemo(
    () =>
      new DefaultChatTransport({
        api: "/api/chat",
        headers: (): Record<string, string> => {
          const token = getAccessToken();
          if (token) return { Authorization: `Bearer ${token}` };
          return {};
        },
      }),
    [getAccessToken]
  );

  const { messages, status, sendMessage, error } = useChat({ transport });

  const isLoading = status === "streaming" || status === "submitted";

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, status]);

  const handleSend = (message: string, mode: AnswerMode) => {
    void sendMessage({
      text: message,
    }, {
      body: {
        mode,
        subjectId: subjectId ?? undefined,
      },
    });
  };

  return (
    <div className="flex h-full flex-col">
      {/* Messages Area */}
      <ScrollArea className="flex-1" ref={scrollRef}>
        <div className="mx-auto max-w-3xl space-y-6 p-6">
          {messages.length === 0 && !isLoading && <EmptyState />}

          {messages.map((message, idx) => {
            const isLast = idx === messages.length - 1;
            const isAssistantStreaming =
              isLast && message.role === "assistant" && isLoading;

            const content = getTextFromParts(
              message.parts as Array<{ type: string; text?: string }>
            );

            if (message.role === "assistant") {
              const { text, citations } = parseCitations(content);
              return (
                <MessageBubble
                  key={message.id}
                  role="assistant"
                  content={text}
                  citations={citations}
                  isStreaming={isAssistantStreaming}
                />
              );
            }

            return (
              <MessageBubble
                key={message.id}
                role="user"
                content={content}
              />
            );
          })}

          {/* Loading indicator when waiting for first token */}
          {isLoading &&
            messages.length > 0 &&
            messages[messages.length - 1].role === "user" && (
              <MessageBubble
                role="assistant"
                content=""
                isStreaming
              />
            )}

          {error && (
            <div className="rounded-xl border border-destructive/30 bg-destructive/5 p-4 text-center">
              <p className="text-sm font-medium text-destructive">
                Something went wrong
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                {error.message || "Please try again."}
              </p>
            </div>
          )}
        </div>
      </ScrollArea>

      {/* Sticky Input */}
      <ChatInput onSend={handleSend} isLoading={isLoading} />
    </div>
  );
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center py-20 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
        <MessageSquare className="h-7 w-7 text-muted-foreground" />
      </div>
      <h3 className="mt-4 text-lg font-semibold text-foreground">
        Ask Your Study Materials
      </h3>
      <p className="mt-1 max-w-md text-sm text-muted-foreground">
        Type a question below and get answers sourced from your uploaded
        documents. Select an answer mode to get exam-format responses.
      </p>
      <div className="mt-6 grid max-w-lg grid-cols-2 gap-2">
        {[
          "Explain normalization in DBMS",
          "Give me 5-mark answer on OS scheduling",
          "Generate MCQs on sorting algorithms",
          "Summarize Unit 3 of CN",
        ].map((q) => (
          <div
            key={q}
            className="rounded-lg border border-border/50 bg-muted/30 px-3 py-2 text-left text-xs text-muted-foreground"
          >
            &ldquo;{q}&rdquo;
          </div>
        ))}
      </div>
    </div>
  );
}
