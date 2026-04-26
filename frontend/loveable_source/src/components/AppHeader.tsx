import { FlaskConical } from "lucide-react";
import { StatusBadge } from "./StatusBadge";

export function AppHeader() {
  return (
    <header className="sticky top-0 z-30 border-b border-border bg-background/85 backdrop-blur supports-[backdrop-filter]:bg-background/70">
      <div className="mx-auto flex h-14 max-w-[1480px] items-center justify-between gap-4 px-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-7 w-7 items-center justify-center rounded-md bg-ink text-background">
            <FlaskConical className="h-3.5 w-3.5" />
          </div>
          <div className="leading-tight">
            <div className="font-display text-[15px] text-ink">
              AccelP3
              <span className="text-muted-foreground"> Clinical Trial Planner</span>
            </div>
            <div className="text-[10.5px] uppercase tracking-[0.16em] text-muted-foreground">
              Research workspace
            </div>
          </div>
        </div>

        <div className="hidden items-center gap-3 md:flex">
          <StatusBadge variant="neutral">Workspace | Influenza_001</StatusBadge>
          <StatusBadge variant="info" dot>
            Connected
          </StatusBadge>
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-primary-soft text-[11px] font-medium text-primary">
            JR
          </div>
        </div>
      </div>
    </header>
  );
}
