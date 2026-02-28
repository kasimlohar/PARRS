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
  if (idx === -1) return { text: content, citations: [] };

  const text = content.substring(0, idx).trim();
  const jsonStr = content.substring(idx + delimiter.length).trim();

  try {
    const citations = JSON.parse(jsonStr) as Citation[];
    return { text, citations };
  } catch {
    return { text: content, citations: [] };
  }
}

export function ChatWindow() {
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
      body: { mode },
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
              <p className="text-sm text-destructive">
                Something went wrong. Please try again.
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                {error.message}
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
    <div className="flex flex-col items-center justify-center py-24 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
        <MessageSquare className="h-7 w-7 text-muted-foreground" />
      </div>
      <h3 className="mt-4 text-lg font-semibold text-foreground">
        Start a Conversation
      </h3>
      <p className="mt-1 max-w-sm text-sm text-muted-foreground">
        Ask questions about your study materials. Choose an answer mode and get
        exam-focused, source-cited responses.
      </p>
    </div>
  );
}
