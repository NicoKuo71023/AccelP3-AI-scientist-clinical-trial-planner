import { Sparkles } from "lucide-react";
import { SectionHeader } from "./SectionHeader";
import type { ThinkingUpdate } from "@/lib/seed-data";
import { cn } from "@/lib/utils";

interface ThinkingPanelProps {
  updates: ThinkingUpdate[];
  active: boolean;
}

export function ThinkingPanel({ updates, active }: ThinkingPanelProps) {
  return (
    <section className="panel p-5">
      <SectionHeader
        eyebrow="Workflow"
        title="Research assistant"
        trailing={
          <div className="flex items-center gap-1.5 text-[11.5px] text-muted-foreground">
            <span
              className={cn(
                "h-1.5 w-1.5 rounded-full",
                active ? "bg-[hsl(var(--success))] animate-soft-pulse" : "bg-muted-foreground/50",
              )}
            />
            {active ? "Working" : "Idle"}
          </div>
        }
      />

      {updates.length === 0 ? (
        <div className="mt-4 rounded-md border border-dashed border-border bg-paper-elevated p-5 text-center">
          <Sparkles className="mx-auto h-5 w-5 text-muted-foreground/70" />
          <p className="mt-2 text-[12.5px] text-muted-foreground">
            Workflow updates will appear here as the assistant works.
          </p>
        </div>
      ) : (
        <ol className="relative mt-4 space-y-3 pl-4 before:absolute before:left-[5px] before:top-1.5 before:bottom-1.5 before:w-px before:bg-border">
          {updates.map((u, i) => {
            const isLast = i === updates.length - 1;
            return (
              <li
                key={u.id}
                className="relative animate-fade-in-up"
                style={{ animationDelay: `${i * 0.05}s` }}
              >
                <span
                  className={cn(
                    "absolute -left-[14px] top-1.5 h-2.5 w-2.5 rounded-full border-2 border-background",
                    isLast && active
                      ? "bg-primary animate-soft-pulse"
                      : "bg-[hsl(var(--success))]",
                  )}
                />
                <div className="text-[13px] leading-relaxed text-ink">
                  {u.text}
                </div>
                <div className="mt-0.5 font-mono text-[10.5px] uppercase tracking-wider text-muted-foreground/70">
                  {u.timestamp}
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
