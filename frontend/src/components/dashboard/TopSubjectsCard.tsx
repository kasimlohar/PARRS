"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import type { SubjectQueryCount } from "@/types";

interface TopSubjectsCardProps {
  data: SubjectQueryCount[];
}

export function TopSubjectsCard({ data }: TopSubjectsCardProps) {
  const maxCount = Math.max(...data.map((d) => d.queryCount), 1);

  return (
    <Card className="rounded-2xl border border-border/60 shadow-sm">
      <CardHeader className="pb-2">
        <CardTitle className="text-base font-semibold">
          Top Subjects by Queries
        </CardTitle>
      </CardHeader>
      <CardContent>
        {data.length === 0 || data.every((d) => d.queryCount === 0) ? (
          <div className="flex h-[120px] items-center justify-center">
            <p className="text-sm text-muted-foreground">
              No subject activity yet. Create subjects and start querying!
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {data
              .filter((d) => d.queryCount > 0)
              .map((subj) => (
                <div key={subj.subjectId} className="space-y-1">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-foreground truncate max-w-[200px]">
                      {subj.subjectName}
                    </span>
                    <span className="text-muted-foreground tabular-nums">
                      {subj.queryCount} {subj.queryCount === 1 ? "query" : "queries"}
                    </span>
                  </div>
                  <Progress
                    value={(subj.queryCount / maxCount) * 100}
                    className="h-2"
                  />
                </div>
              ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
