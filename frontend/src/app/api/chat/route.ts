import {
  createUIMessageStream,
  createUIMessageStreamResponse,
} from "ai";
import type { AnswerMode } from "@/types";

const BACKEND_URL = process.env.BACKEND_API_URL ?? "http://localhost:8000";

interface IncomingMessage {
  role: string;
  parts?: Array<{ type: string; text?: string }>;
  content?: string;
}

interface ChatRequestBody {
  messages: IncomingMessage[];
  mode?: AnswerMode;
  subjectId?: string;
}

function extractTextFromMessage(msg: IncomingMessage): string {
  if (msg.parts) {
    return msg.parts
      .filter((p) => p.type === "text" && p.text)
      .map((p) => p.text)
      .join("");
  }
  return msg.content ?? "";
}

export async function POST(req: Request): Promise<Response> {
  const body = (await req.json()) as ChatRequestBody;
  const { messages, mode = "normal", subjectId } = body;

  if (!messages || messages.length === 0) {
    return new Response("Messages are required", { status: 400 });
  }

  const lastMessage = messages[messages.length - 1];
  const query = extractTextFromMessage(lastMessage);

  const conversationHistory = messages.slice(0, -1).map((m) => ({
    role: m.role,
    content: extractTextFromMessage(m),
  }));

  // Forward the authorization header from the client request
  const authHeader = req.headers.get("authorization") ?? "";

  const stream = createUIMessageStream({
    execute: async ({ writer }) => {
      const backendResponse = await fetch(`${BACKEND_URL}/api/rag-query`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(authHeader ? { Authorization: authHeader } : {}),
          Accept: "text/event-stream",
        },
        body: JSON.stringify({
          query,
          mode,
          conversationHistory,
          ...(subjectId ? { subject_id: subjectId } : {}),
        }),
      });

      if (!backendResponse.ok) {
        const errorText = await backendResponse.text().catch(() => "Backend error");
        writer.write({ type: "error", errorText: `Backend error: ${errorText}` });
        return;
      }

      const contentType = backendResponse.headers.get("content-type") ?? "";

      if (contentType.includes("text/event-stream")) {
        const reader = backendResponse.body?.getReader();
        if (!reader) {
          writer.write({ type: "error", errorText: "No response body" });
          return;
        }

        const decoder = new TextDecoder();
        const partId = "text-0";
        writer.write({ type: "text-start", id: partId });

        let done = false;
        while (!done) {
          const result = await reader.read();
          done = result.done;
          if (result.value) {
            const text = decoder.decode(result.value, { stream: true });
            const lines = text.split("\n");
            for (const line of lines) {
              if (line.startsWith("data: ")) {
                const data = line.slice(6);
                if (data === "[DONE]") continue;
                try {
                  const parsed = JSON.parse(data) as Record<string, unknown>;

                  // Handle error event from backend
                  if (parsed.error && typeof parsed.error === "string") {
                    writer.write({ type: "error", errorText: parsed.error });
                    continue;
                  }

                  // Handle citations event from backend
                  if (parsed.citations && Array.isArray(parsed.citations)) {
                    const citationBlock = `\n\n<!-- CITATIONS -->\n${JSON.stringify(parsed.citations)}`;
                    writer.write({ type: "text-delta", delta: citationBlock, id: partId });
                    continue;
                  }

                  const token = (parsed.token ?? parsed.text ?? parsed.content ?? data) as string;
                  writer.write({ type: "text-delta", delta: token, id: partId });
                } catch {
                  writer.write({ type: "text-delta", delta: data, id: partId });
                }
              }
            }
          }
        }

        writer.write({ type: "text-end", id: partId });
      } else {
        // Non-streaming JSON response — backend wraps in ApiResponse { success, data }
        interface BackendApiResponse {
          success?: boolean;
          data?: {
            answer?: string;
            citations?: Array<{
              documentName: string;
              pageNumber: number;
              similarityScore: number;
              chunkPreview?: string;
            }>;
          };
          // Direct fields (fallback if not wrapped)
          answer?: string;
          response?: string;
          content?: string;
          citations?: Array<{
            documentName: string;
            pageNumber: number;
            similarityScore: number;
            chunkPreview?: string;
          }>;
        }

        const json = (await backendResponse.json()) as BackendApiResponse;

        // Unwrap ApiResponse wrapper if present
        const inner = json.data ?? json;
        const answer = inner.answer ?? (inner as Record<string, unknown>).response as string ?? (inner as Record<string, unknown>).content as string ?? "";
        const citations = inner.citations ?? [];

        let fullText = answer;
        if (citations.length > 0) {
          fullText += `\n\n<!-- CITATIONS -->\n${JSON.stringify(citations)}`;
        }

        const partId = "text-0";
        writer.write({ type: "text-start", id: partId });
        writer.write({ type: "text-delta", delta: fullText, id: partId });
        writer.write({ type: "text-end", id: partId });
      }
    },
    onError: (error) => {
      return error instanceof Error ? error.message : "Unknown error";
    },
  });

  return createUIMessageStreamResponse({ stream });
}
