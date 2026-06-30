"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Settings, LogOut, User, Mail } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { getSupabaseBrowserClient } from "@/lib/supabase/client";

export default function SettingsPage() {
  const router = useRouter();
  const [email, setEmail] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [signingOut, setSigningOut] = useState(false);

  useEffect(() => {
    const sb = getSupabaseBrowserClient();
    sb.auth.getUser().then(({ data }) => {
      setEmail(data.user?.email ?? null);
      setLoading(false);
    });
  }, []);

  const handleSignOut = async () => {
    setSigningOut(true);
    const sb = getSupabaseBrowserClient();
    await sb.auth.signOut();
    router.push("/login");
  };

  return (
    <div className="mx-auto max-w-2xl p-6 lg:p-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">
          Settings
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Account information and application preferences.
        </p>
      </div>

      {/* Account Info */}
      <Card className="mt-6 rounded-2xl border border-border/60 shadow-sm">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base font-semibold">
            <User className="h-4 w-4 text-muted-foreground" />
            Account
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-3 rounded-xl border border-border/40 p-3.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary/10">
              <Mail className="h-4 w-4 text-primary" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs text-muted-foreground">Email</p>
              {loading ? (
                <Skeleton className="mt-1 h-4 w-48" />
              ) : (
                <p className="truncate text-sm font-medium text-foreground">
                  {email ?? "Unknown"}
                </p>
              )}
            </div>
          </div>

          <Button
            variant="destructive"
            className="w-full rounded-xl"
            onClick={handleSignOut}
            disabled={signingOut}
          >
            <LogOut className="mr-2 h-4 w-4" />
            {signingOut ? "Signing out..." : "Sign Out"}
          </Button>
        </CardContent>
      </Card>

      {/* About */}
      <Card className="mt-4 rounded-2xl border border-border/60 shadow-sm">
        <CardHeader className="pb-3">
          <CardTitle className="flex items-center gap-2 text-base font-semibold">
            <Settings className="h-4 w-4 text-muted-foreground" />
            About
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-2 text-sm text-muted-foreground">
            <div className="flex justify-between">
              <span>Application</span>
              <span className="font-medium text-foreground">PARRS</span>
            </div>
            <div className="flex justify-between">
              <span>Version</span>
              <span className="font-medium text-foreground">1.0.0 MVP</span>
            </div>
            <div className="flex justify-between">
              <span>Phase</span>
              <span className="font-medium text-foreground">Phase 1 — Core Features</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
