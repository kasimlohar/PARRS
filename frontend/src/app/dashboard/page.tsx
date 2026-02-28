"use client";

import { useEffect, useState } from "react";
import {
  BookOpen,
  FileText,
  Database,
  Clock,
} from "lucide-react";
import { StatsCard } from "@/components/StatsCard";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { fetchDashboardStats } from "@/lib/api";
import { mockFetchDashboardStats } from "@/lib/mock-data";
import type { DashboardStats, RecentQuery } from "@/types";

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchDashboardStats()
      .then((res) => setStats(res.data))
      .catch(() => {
        // Backend unavailable — fall back to mock data
        return mockFetchDashboardStats().then((res) => setStats(res.data));
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <DashboardSkeleton />;

  if (error) {
    return (
      <div className="p-6 lg:p-8">
        <DashboardHeader />
        <div className="mt-6 rounded-2xl border border-destructive/30 bg-destructive/5 p-6 text-center">
          <p className="text-sm text-destructive">
            Failed to load dashboard data. Please ensure the backend is running.
          </p>
          <p className="mt-1 text-xs text-muted-foreground">{error}</p>
        </div>
        {/* Show placeholder cards when API is unavailable */}
        <PlaceholderStats />
      </div>
    );
  }

  return (
    <div className="p-6 lg:p-8">
      <DashboardHeader />

      <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <StatsCard
          title="Total Subjects"
          value={stats?.totalSubjects ?? 0}
          icon={BookOpen}
          description="Active subjects"
        />
        <StatsCard
          title="Total Documents"
          value={stats?.totalDocuments ?? 0}
          icon={FileText}
          description="Uploaded materials"
        />
        <StatsCard
          title="Chunks Indexed"
          value={stats?.totalChunksIndexed ?? 0}
          icon={Database}
          description="Searchable segments"
        />
      </div>

      {/* Recent Queries */}
      <Card className="mt-6 rounded-2xl border border-border/60 shadow-sm">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base font-semibold">
            <Clock className="h-4 w-4 text-muted-foreground" />
            Recent Queries
          </CardTitle>
        </CardHeader>
        <CardContent>
          {stats?.recentQueries && stats.recentQueries.length > 0 ? (
            <div className="space-y-3">
              {stats.recentQueries.map((q: RecentQuery) => (
                <div
                  key={q.id}
                  className="flex items-start justify-between gap-4 rounded-xl border border-border/40 p-3.5 transition-colors hover:bg-accent/50"
                >
                  <div className="flex-1 space-y-1">
                    <p className="text-sm font-medium text-foreground line-clamp-1">
                      {q.query}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {q.subjectName} &middot;{" "}
                      {new Date(q.createdAt).toLocaleDateString()}
                    </p>
                  </div>
                  <Badge variant="secondary" className="shrink-0 text-xs">
                    {q.mode}
                  </Badge>
                </div>
              ))}
            </div>
          ) : (
            <p className="py-8 text-center text-sm text-muted-foreground">
              No recent queries yet. Start a conversation in the Chat tab.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function DashboardHeader() {
  return (
    <div>
      <h1 className="text-2xl font-bold tracking-tight text-foreground">
        Dashboard
      </h1>
      <p className="mt-1 text-sm text-muted-foreground">
        Overview of your academic materials and activity.
      </p>
    </div>
  );
}

function PlaceholderStats() {
  return (
    <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
      <StatsCard title="Total Subjects" value="—" icon={BookOpen} />
      <StatsCard title="Total Documents" value="—" icon={FileText} />
      <StatsCard title="Chunks Indexed" value="—" icon={Database} />
    </div>
  );
}

function DashboardSkeleton() {
  return (
    <div className="p-6 lg:p-8">
      <Skeleton className="h-8 w-40" />
      <Skeleton className="mt-2 h-4 w-64" />
      <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {Array.from({ length: 3 }).map((_, i) => (
          <Skeleton key={i} className="h-28 rounded-2xl" />
        ))}
      </div>
      <Skeleton className="mt-6 h-64 rounded-2xl" />
    </div>
  );
}
