import { BookOpen, FileText, ArrowRight } from "lucide-react";
import Link from "next/link";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { Subject } from "@/types";

interface SubjectCardProps {
  subject: Subject;
}

export function SubjectCard({ subject }: SubjectCardProps) {
  return (
    <Card className="group rounded-2xl border border-border/60 shadow-sm transition-all duration-200 hover:border-border hover:shadow-md">
      <CardContent className="flex flex-col gap-4 p-5">
        <div className="flex items-start justify-between">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10">
            <BookOpen className="h-5 w-5 text-primary" />
          </div>
          <Badge variant="secondary" className="text-xs">
            Sem {subject.semester}
          </Badge>
        </div>

        <div className="space-y-1">
          <h3 className="text-base font-semibold text-foreground line-clamp-1">
            {subject.name}
          </h3>
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <FileText className="h-3 w-3" />
            <span>
              {subject.documentCount} document
              {subject.documentCount !== 1 ? "s" : ""}
            </span>
          </div>
        </div>

        <Button
          asChild
          variant="ghost"
          className="mt-auto w-full justify-between rounded-xl text-sm font-medium transition-colors group-hover:bg-accent"
        >
          <Link href={`/chat?subject=${subject.id}`}>
            Open
            <ArrowRight className="h-4 w-4" />
          </Link>
        </Button>
      </CardContent>
    </Card>
  );
}
