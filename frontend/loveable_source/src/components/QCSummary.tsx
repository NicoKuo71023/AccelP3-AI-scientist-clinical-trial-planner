import { CheckCircle2, BookOpen } from "lucide-react";
import { StatusBadge } from "./StatusBadge";
import { SectionHeader } from "./SectionHeader";
import type { QCResult } from "@/lib/seed-data";

interface QCSummaryProps {
  qc: QCResult | null;
  status: "idle" | "running" | "done";
}

const Field = ({ label, value }: { label: string; value: string }) => (
  <div className="grid grid-cols-[88px_1fr] items-baseline gap-3">
    <div className="label-eyebrow pt-0.5">{label}</div>
    <div className="text-[13px] leading-relaxed text-ink">{value}</div>
  </div>
);

export function QCSummary({ qc, status }: QCSummaryProps) {
  return (
    <section className="panel p-5">
      <SectionHeader
        eyebrow="Step 2"
        title="Literature QC"
        trailing={
          status === "done" ? (
            <StatusBadge variant="success" dot>
              Complete
            </StatusBadge>
          ) : status === "running" ? (
            <StatusBadge variant="info" dot>
              Reviewing
            </StatusBadge>
          ) : (
            <StatusBadge variant="neutral">Awaiting</StatusBadge>
          )
        }
      />

      {status === "idle" && (
        <div className="mt-4 rounded-md border border-dashed border-border bg-paper-elevated p-5 text-center">
          <BookOpen className="mx-auto h-5 w-5 text-muted-foreground/70" />
          <p className="mt-2 text-[12.5px] text-muted-foreground">
            Run literature QC to confirm disease, intervention, endpoint, and
            prior-study coverage.
          </p>
        </div>
      )}

      {status === "running" && (
        <div className="mt-4 space-y-2.5">
          {[60, 80, 45, 70].map((width, index) => (
            <div
              key={index}
              className="h-2.5 animate-soft-pulse rounded bg-muted"
              style={{ width: `${width}%`, animationDelay: `${index * 0.15}s` }}
            />
          ))}
        </div>
      )}

      {status === "done" && qc && (
        <div className="mt-4 space-y-3 animate-fade-in-up">
          <Field label="Disease" value={qc.disease} />
          <div className="h-px bg-border/60" />
          <Field label="Intervention" value={qc.intervention} />
          <div className="h-px bg-border/60" />
          <Field label="Endpoint" value={qc.endpoint} />
          <div className="h-px bg-border/60" />
          <div className="grid grid-cols-[88px_1fr] items-baseline gap-3">
            <div className="label-eyebrow pt-0.5">Novelty</div>
            <div>
              <div className="flex items-center gap-2">
                <StatusBadge variant="info">{qc.noveltySignal}</StatusBadge>
              </div>
              <p className="mt-1.5 text-[12.5px] leading-relaxed text-muted-foreground">
                {qc.noveltyNote}
              </p>
            </div>
          </div>
          <div className="h-px bg-border/60" />
          <div className="flex items-center justify-between pt-1">
            <div className="flex items-center gap-2 text-[12.5px] text-ink-soft">
              <CheckCircle2 className="h-3.5 w-3.5 text-[hsl(var(--success))]" />
              {qc.references.length} references ready for review
            </div>
            <span className="text-[11.5px] text-muted-foreground">
              Read them in the center panel
            </span>
          </div>
        </div>
      )}
    </section>
  );
}
