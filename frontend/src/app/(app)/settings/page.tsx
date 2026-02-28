import { Settings } from "lucide-react";

export default function SettingsPage() {
  return (
    <div className="p-6 lg:p-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">
          Settings
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Application preferences and configuration.
        </p>
      </div>

      <div className="mt-16 flex flex-col items-center justify-center text-center">
        <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-muted">
          <Settings className="h-7 w-7 text-muted-foreground" />
        </div>
        <h3 className="mt-4 text-lg font-semibold text-foreground">
          Coming Soon
        </h3>
        <p className="mt-1 max-w-sm text-sm text-muted-foreground">
          Authentication, theme preferences, and API configuration will be
          available here in a future update.
        </p>
      </div>
    </div>
  );
}
