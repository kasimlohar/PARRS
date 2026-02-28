"use client";

import { useEffect, useState, useCallback } from "react";
import { Plus, BookOpen } from "lucide-react";
import { SubjectCard } from "@/components/SubjectCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { fetchSubjects, createSubject } from "@/lib/api";
import { mockFetchSubjects, mockCreateSubject } from "@/lib/mock-data";
import type { Subject } from "@/types";

export default function SubjectsPage() {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [dialogOpen, setDialogOpen] = useState(false);

  // Form state
  const [newName, setNewName] = useState("");
  const [newSemester, setNewSemester] = useState("1");
  const [creating, setCreating] = useState(false);

  const loadSubjects = useCallback(() => {
    setLoading(true);
    fetchSubjects()
      .then((res) => setSubjects(res.data))
      .catch(() => {
        return mockFetchSubjects().then((res) => setSubjects(res.data));
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    loadSubjects();
  }, [loadSubjects]);

  const handleCreate = async () => {
    if (!newName.trim()) return;
    setCreating(true);

    try {
      const payload = { name: newName.trim(), semester: parseInt(newSemester, 10) };
      try {
        await createSubject(payload);
      } catch {
        // Backend unavailable — use mock
        await mockCreateSubject(payload);
      }
      setNewName("");
      setNewSemester("1");
      setDialogOpen(false);
      loadSubjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create subject");
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="p-6 lg:p-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">
            Subjects
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage your academic subjects and associated materials.
          </p>
        </div>

        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger asChild>
            <Button className="rounded-xl">
              <Plus className="mr-2 h-4 w-4" />
              New Subject
            </Button>
          </DialogTrigger>
          <DialogContent className="rounded-2xl sm:max-w-md">
            <DialogHeader>
              <DialogTitle>Create Subject</DialogTitle>
              <DialogDescription>
                Add a new subject to organize your study materials.
              </DialogDescription>
            </DialogHeader>

            <div className="space-y-4 py-2">
              <div>
                <label className="mb-1.5 block text-sm font-medium">
                  Subject Name
                </label>
                <Input
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="e.g., Data Structures & Algorithms"
                  className="rounded-xl"
                  onKeyDown={(e) => {
                    if (e.key === "Enter") void handleCreate();
                  }}
                />
              </div>

              <div>
                <label className="mb-1.5 block text-sm font-medium">
                  Semester
                </label>
                <Select value={newSemester} onValueChange={setNewSemester}>
                  <SelectTrigger className="rounded-xl">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {Array.from({ length: 8 }, (_, i) => (
                      <SelectItem key={i + 1} value={String(i + 1)}>
                        Semester {i + 1}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            <DialogFooter>
              <Button
                onClick={handleCreate}
                disabled={!newName.trim() || creating}
                className="rounded-xl"
              >
                {creating ? "Creating..." : "Create Subject"}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      {/* Error */}
      {error && (
        <div className="mt-6 rounded-2xl border border-destructive/30 bg-destructive/5 p-4 text-center">
          <p className="text-sm text-destructive">
            Failed to load subjects. Please ensure the backend is running.
          </p>
          <p className="mt-1 text-xs text-muted-foreground">{error}</p>
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-48 rounded-2xl" />
          ))}
        </div>
      )}

      {/* Subjects Grid */}
      {!loading && subjects.length > 0 && (
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {subjects.map((subject) => (
            <SubjectCard key={subject.id} subject={subject} />
          ))}
        </div>
      )}

      {/* Empty State */}
      {!loading && !error && subjects.length === 0 && (
        <div className="mt-16 flex flex-col items-center justify-center text-center">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
            <BookOpen className="h-7 w-7 text-muted-foreground" />
          </div>
          <h3 className="mt-4 text-lg font-semibold text-foreground">
            No Subjects Yet
          </h3>
          <p className="mt-1 max-w-sm text-sm text-muted-foreground">
            Create your first subject to start organizing study materials and
            asking questions.
          </p>
        </div>
      )}
    </div>
  );
}
