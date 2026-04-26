import { Check, Circle, Loader2, FileCheck2, BookMarked, Workflow } from "lucide-react";
import { SectionHeader } from "./SectionHeader";
import { StatusBadge } from "./StatusBadge";
import { cn } from "@/lib/utils";

export type StepKey = "question" | "qc" | "evidence" | "plan" | "review";
export type StepState = "idle" | "active" | "done";

interface WorkflowStatusProps {
  steps: { key: StepKey; label: string; state: StepState }[];
  references: number;
  hasPlan: boolean;
}

export function WorkflowStatus({
  steps,
  references,
  hasPlan,
}: WorkflowStatusProps) {
  return (
    <div className="space-y-4">
      {/* Workflow checklist */}
      <section className="panel p-5">
        <SectionHeader
          eyebrow="Progress"
          title="Workflow"
          trailing={
            <StatusBadge variant={hasPlan ? "success" : "info"} dot>
              {hasPlan ? "Plan ready" : "In flight"}
            </StatusBadge>
          }
        />
        <ol className="mt-4 space-y-2">
          {steps.map((s) => (
            <li
              key={s.key}
              className={cn(
                "flex items-start gap-3 rounded-md border px-3 py-2.5 transition-colors",
                s.state === "active"
                  ? "border-primary/30 bg-primary-soft/50"
                  : s.state === "done"
                  ? "border-border bg-card"
                  : "border-border bg-paper-elevated",
              )}
            >
              <div className="mt-0.5 shrink-0">
                {s.state === "done" ? (
                  <div className="flex h-4 w-4 items-center justify-center rounded-full bg-[hsl(var(--success))] text-white">
                    <Check className="h-2.5 w-2.5" strokeWidth={3} />
                  </div>
                ) : s.state === "active" ? (
                  <Loader2 className="h-4 w-4 animate-spin text-primary" />
                ) : (
                  <Circle className="h-4 w-4 text-muted-foreground/50" />
                )}
              </div>
              <div className="min-w-0 flex-1">
                <div
                  className={cn(
                    "text-[13px] font-medium",
                    s.state === "idle" ? "text-muted-foreground" : "text-ink",
                  )}
                >
                  {s.label}
                </div>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {/* Artifacts */}
      <section className="panel p-5">
        <SectionHeader eyebrow="Results" title="Artifacts" />
        <ul className="mt-4 space-y-2">
          <ArtifactRow
            icon={BookMarked}
            label="Literature QC report"
            ready={references > 0}
          />
          <ArtifactRow
            icon={Workflow}
            label="Trial design summary"
            ready={hasPlan}
          />
          <ArtifactRow
            icon={FileCheck2}
            label="Internal review notes"
            ready={hasPlan}
          />
        </ul>
      </section>
    </div>
  );
}

function ArtifactRow({
  icon: Icon,
  label,
  ready,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  ready: boolean;
}) {
  return (
    <li className="flex items-center justify-between gap-3 rounded-md border border-border bg-paper-elevated px-3 py-2">
      <div className="flex items-center gap-2.5 min-w-0">
        <Icon className="h-3.5 w-3.5 text-primary shrink-0" />
        <span
          className={cn(
            "truncate text-[13px]",
            ready ? "text-ink" : "text-muted-foreground",
          )}
        >
          {label}
        </span>
      </div>
      <StatusBadge variant={ready ? "success" : "neutral"}>
        {ready ? "Ready" : "Pending"}
      </StatusBadge>
    </li>
  );
}
