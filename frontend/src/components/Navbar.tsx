"use client";

import { Menu } from "lucide-react";
import { Button } from "@/components/ui/button";
import { APP_NAME } from "@/lib/constants";

interface NavbarProps {
  onMenuClick: () => void;
}

export function Navbar({ onMenuClick }: NavbarProps) {
  return (
    <header className="sticky top-0 z-30 flex h-14 items-center gap-4 border-b border-border bg-card/80 px-4 backdrop-blur-md lg:px-6">
      <Button
        variant="ghost"
        size="icon"
        className="lg:hidden"
        onClick={onMenuClick}
        aria-label="Open sidebar"
      >
        <Menu className="h-5 w-5" />
      </Button>

      <div className="flex-1">
        <h2 className="text-sm font-medium text-foreground lg:hidden">
          {APP_NAME}
        </h2>
      </div>

      {/* Placeholder for future auth avatar / notifications */}
      <div className="flex items-center gap-2">
        <div className="h-8 w-8 rounded-full bg-muted" />
      </div>
    </header>
  );
}
