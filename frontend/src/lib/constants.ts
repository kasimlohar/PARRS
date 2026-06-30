import type { AnswerMode } from "@/types";

export const ANSWER_MODES: { value: AnswerMode; label: string; description: string }[] = [
  { value: "normal", label: "Normal Explanation", description: "Detailed conceptual explanation" },
  { value: "2-mark", label: "2-Mark Answer", description: "Brief, concise answer" },
  { value: "5-mark", label: "5-Mark Answer", description: "Structured medium-length answer" },
  { value: "long-answer", label: "Long Answer", description: "Comprehensive detailed answer" },
  { value: "mcq", label: "MCQ Generation", description: "Generate multiple-choice questions" },
  { value: "summary", label: "Summary Mode", description: "Concise topic summary" },
];

export const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: "LayoutDashboard" as const },
  { href: "/chat", label: "Chat", icon: "MessageSquare" as const },
  { href: "/upload", label: "Upload Materials", icon: "Upload" as const },
  { href: "/subjects", label: "Subjects", icon: "BookOpen" as const },
  { href: "/settings", label: "Settings", icon: "Settings" as const },
] as const;

export const APP_NAME = "PARRS";
export const APP_DESCRIPTION = "Personalized Academic Retrieval & Revision System";
