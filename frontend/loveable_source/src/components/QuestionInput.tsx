import { useState } from "react";
import { Microscope, Loader2, FileText } from "lucide-react";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface QuestionInputProps {
  value: string;
  onChange: (value: string) => void;
  onRunQC: () => void;
  onGeneratePlan: () => void;
  qcStatus: "idle" | "running" | "done";
  planStatus: "idle" | "running" | "done";
}

export function QuestionInput({
  value,
  onChange,
  onRunQC,
  onGeneratePlan,
  qcStatus,
  planStatus,
}: QuestionInputProps) {
  const [focused, setFocused] = useState(false);
  const planDisabled = qcStatus !== "done" || planStatus === "running";

  return (
    <section className="panel p-5">
      <div className="mb-3 flex items-center gap-2">
        <div className="flex h-7 w-7 items-center justify-center rounded-md bg-primary-soft text-primary">
          <Microscope className="h-3.5 w-3.5" />
        </div>
        <div>
          <div className="label-eyebrow">Step 1</div>
          <h2 className="font-display text-[15px] leading-tight text-ink">
            Scientific question
          </h2>
        </div>
      </div>

      <div
        className={cn(
          "rounded-md border bg-paper-elevated transition-colors",
          focused ? "border-primary/40 ring-2 ring-primary/10" : "border-border",
        )}
      >
        <Textarea
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          placeholder="Design a Phase 3 clinical trial for oseltamivir in influenza based on Phase 2 evidence showing improvement in time to alleviation of illness."
          className="min-h-[160px] resize-none border-0 bg-transparent text-[14.5px] leading-relaxed text-ink placeholder:text-muted-foreground/70 focus-visible:ring-0 focus-visible:ring-offset-0"
        />
      </div>

      <p className="mt-3 text-[12.5px] leading-relaxed text-muted-foreground">
        AccelP3 first runs a literature quality check, then drafts a structured
        Phase 3 plan grounded in the retrieved evidence.
      </p>

      <div className="mt-4 flex flex-col gap-2">
        <Button
          onClick={onRunQC}
          disabled={qcStatus === "running" || planStatus === "running" || !value.trim()}
          className="w-full justify-center gap-1.5 bg-primary px-3 text-[13px] font-medium text-primary-foreground shadow-soft hover:bg-primary/92"
        >
          {qcStatus === "running" ? (
            <>
              <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin" />
              <span className="truncate">Running literature QC</span>
            </>
          ) : qcStatus === "done" ? (
            <>
              <Microscope className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">Re-run literature QC</span>
            </>
          ) : (
            <>
              <Microscope className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">Run literature QC</span>
            </>
          )}
        </Button>

        <Button
          onClick={onGeneratePlan}
          disabled={planDisabled}
          variant="outline"
          className="w-full justify-center gap-1.5 border-border bg-paper-elevated px-3 text-[13px] text-ink hover:bg-accent hover:text-accent-foreground disabled:opacity-50"
        >
          {planStatus === "running" ? (
            <>
              <Loader2 className="h-3.5 w-3.5 shrink-0 animate-spin" />
              <span className="truncate">Generating trial plan</span>
            </>
          ) : (
            <>
              <FileText className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">Generate trial plan</span>
            </>
          )}
        </Button>
      </div>

      {qcStatus !== "done" && (
        <p className="mt-2.5 text-[11.5px] text-muted-foreground/80">
          Full plan generation unlocks after the literature QC step completes.
        </p>
      )}
    </section>
  );
}
