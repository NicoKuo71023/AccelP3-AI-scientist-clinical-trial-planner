import { useEffect, useMemo, useState } from "react";
import { AppHeader } from "@/components/AppHeader";
import { QuestionInput } from "@/components/QuestionInput";
import { QCSummary } from "@/components/QCSummary";
import { EvidencePanel } from "@/components/EvidencePanel";
import { PlanViewer } from "@/components/PlanViewer";
import { ThinkingPanel } from "@/components/ThinkingPanel";
import {
  WorkflowStatus,
  type StepKey,
  type StepState,
} from "@/components/WorkflowStatus";
import {
  INITIAL_QUESTION,
  mapPlanResponse,
  mapPreviewToQC,
  type QCResult,
  type ReviewSummary,
  type ThinkingUpdate,
  type TrialPlan,
} from "@/lib/seed-data";
import { mapJobMessages, pollJob, runQc, startPlan } from "@/lib/api";

type Phase =
  | "idle"
  | "qc-running"
  | "qc-done"
  | "plan-running"
  | "plan-done"
  | "error";

type CenterView = "evidence" | "plan";

const QC_START_MESSAGES: ThinkingUpdate[] = [
  {
    id: "qc-start-1",
    text: "I'm extracting the disease, intervention, endpoint, and Phase 2 signal from your question.",
    timestamp: "Now",
  },
  {
    id: "qc-start-2",
    text: "I'm reviewing related PubMed evidence before the full trial plan is generated.",
    timestamp: "Now",
  },
];

const PLAN_BOOTSTRAP_MESSAGES: ThinkingUpdate[] = [
  {
    id: "plan-bootstrap-1",
    text: "I'm launching the full planning workflow and will stream progress as the job advances.",
    timestamp: "Now",
  },
];

const Index = () => {
  const [question, setQuestion] = useState(INITIAL_QUESTION);
  const [phase, setPhase] = useState<Phase>("idle");
  const [centerView, setCenterView] = useState<CenterView>("evidence");
  const [qc, setQc] = useState<QCResult | null>(null);
  const [plan, setPlan] = useState<TrialPlan | null>(null);
  const [review, setReview] = useState<ReviewSummary | null>(null);
  const [thinking, setThinking] = useState<ThinkingUpdate[]>([]);
  const [revisionRounds, setRevisionRounds] = useState(0);
  const [jobId, setJobId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [logPath, setLogPath] = useState<string | null>(null);

  const qcStatus =
    phase === "qc-running"
      ? "running"
      : phase === "qc-done" || phase === "plan-running" || phase === "plan-done"
        ? "done"
        : "idle";

  const planStatus =
    phase === "plan-running"
      ? "running"
      : phase === "plan-done"
        ? "done"
        : "idle";

  useEffect(() => {
    if (!jobId || phase !== "plan-running") {
      return;
    }

    let cancelled = false;

    const syncJob = async () => {
      try {
        const response = await pollJob(jobId);
        if (cancelled) {
          return;
        }

        setThinking(mapJobMessages(response.messages));

        if (response.status === "success" && response.result) {
          const mapped = mapPlanResponse(response.result);
          setQc(mapped.qc);
          setPlan(mapped.plan);
          setReview(mapped.review);
          setRevisionRounds(mapped.revisionRounds);
          setLogPath(mapped.logPath);
          setPhase("plan-done");
          setCenterView("plan");
          setError(null);
          return;
        }

        if (response.status === "error") {
          setPhase("error");
          setError(response.error || "The workflow failed before returning a plan.");
        }
      } catch (jobError) {
        if (!cancelled) {
          setPhase("error");
          setError(jobError instanceof Error ? jobError.message : String(jobError));
        }
      }
    };

    void syncJob();
    const intervalId = window.setInterval(() => {
      void syncJob();
    }, 2000);

    return () => {
      cancelled = true;
      window.clearInterval(intervalId);
    };
  }, [jobId, phase]);

  const handleRunQC = async () => {
    setPhase("qc-running");
    setCenterView("evidence");
    setPlan(null);
    setReview(null);
    setRevisionRounds(0);
    setJobId(null);
    setError(null);
    setThinking(QC_START_MESSAGES);

    try {
      const preview = await runQc(question);
      const mappedQc = mapPreviewToQC(preview);
      setQc(mappedQc);
      setLogPath(preview.log_path);
      setPhase("qc-done");
      setThinking((previous) => [
        ...previous,
        {
          id: "qc-complete",
          text: `Literature QC is complete. I found ${mappedQc.references.length} references for review before the full plan is generated.`,
          timestamp: "Ready",
        },
      ]);
    } catch (qcError) {
      setPhase("error");
      setError(qcError instanceof Error ? qcError.message : String(qcError));
      setThinking((previous) => [
        ...previous,
        {
          id: "qc-error",
          text: "The literature QC step failed before a preview could be returned.",
          timestamp: "Error",
        },
      ]);
    }
  };

  const handleGeneratePlan = async () => {
    if (qcStatus !== "done") {
      return;
    }

    setPhase("plan-running");
    setCenterView("plan");
    setError(null);
    setThinking((previous) => [...previous, ...PLAN_BOOTSTRAP_MESSAGES]);

    try {
      const job = await startPlan(question);
      setJobId(job.job_id);
      if (job.messages.length > 0) {
        setThinking(mapJobMessages(job.messages));
      }
    } catch (planError) {
      setPhase("error");
      setError(planError instanceof Error ? planError.message : String(planError));
    }
  };

  const steps: { key: StepKey; label: string; state: StepState }[] = useMemo(
    () => [
      {
        key: "question",
        label: "Capture scientific question",
        state: question.trim() ? "done" : "active",
      },
      {
        key: "qc",
        label: "Run literature QC",
        state:
          qcStatus === "done"
            ? "done"
            : qcStatus === "running"
              ? "active"
              : "idle",
      },
      {
        key: "evidence",
        label: "Review supporting evidence",
        state:
          phase === "plan-done" || phase === "plan-running"
            ? "done"
            : qcStatus === "done"
              ? "active"
              : "idle",
      },
      {
        key: "plan",
        label: "Draft Phase 3 trial plan",
        state:
          phase === "plan-done"
            ? "done"
            : phase === "plan-running"
              ? "active"
              : "idle",
      },
      {
        key: "review",
        label: "Internal protocol review",
        state: phase === "plan-done" ? "done" : "idle",
      },
    ],
    [phase, qcStatus, question],
  );

  const hasPlan = phase === "plan-done" && !!plan;
  const references = qc?.references.length ?? 0;

  return (
    <div className="min-h-screen bg-background text-foreground">
      <AppHeader />

      <main className="mx-auto max-w-[1480px] px-6 py-8">
        <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
          <div>
            <div className="label-eyebrow">Trial planning session</div>
            <h1 className="mt-1 font-display text-[28px] leading-tight text-ink">
              From research question to Phase 3 plan
            </h1>
            <p className="mt-1.5 max-w-2xl text-[13.5px] leading-relaxed text-muted-foreground">
              AccelP3 reviews the literature, drafts a structured trial design,
              and surfaces budget, timeline, and regulatory considerations in one
              research workspace.
            </p>
          </div>

          {(phase === "qc-done" || phase === "plan-done" || phase === "plan-running") && (
            <div className="flex rounded-md border border-border bg-paper-elevated p-1">
              <button
                onClick={() => setCenterView("evidence")}
                className={`rounded px-3 py-1.5 text-[12.5px] font-medium transition-colors ${
                  centerView === "evidence"
                    ? "bg-card text-ink shadow-soft"
                    : "text-muted-foreground hover:text-ink"
                }`}
              >
                Evidence
              </button>
              <button
                onClick={() => setCenterView("plan")}
                disabled={!plan}
                className={`rounded px-3 py-1.5 text-[12.5px] font-medium transition-colors ${
                  centerView === "plan"
                    ? "bg-card text-ink shadow-soft"
                    : "text-muted-foreground hover:text-ink disabled:opacity-50"
                }`}
              >
                Trial plan
              </button>
            </div>
          )}
        </div>

        <div className="grid gap-5 lg:grid-cols-[340px_minmax(0,1fr)_300px]">
          <aside className="space-y-4 lg:sticky lg:top-20 lg:self-start">
            <QuestionInput
              value={question}
              onChange={setQuestion}
              onRunQC={handleRunQC}
              onGeneratePlan={handleGeneratePlan}
              qcStatus={qcStatus}
              planStatus={planStatus}
            />

            <section className="panel-paper p-5">
              <div className="label-eyebrow mb-2">How this works</div>
              <ol className="space-y-2 text-[12.5px] leading-relaxed text-ink-soft">
                <li className="flex gap-2.5">
                  <span className="font-mono text-[11px] text-muted-foreground">01</span>
                  <span>Frame the clinical question in plain language.</span>
                </li>
                <li className="flex gap-2.5">
                  <span className="font-mono text-[11px] text-muted-foreground">02</span>
                  <span>Review literature QC before generating the full plan.</span>
                </li>
                <li className="flex gap-2.5">
                  <span className="font-mono text-[11px] text-muted-foreground">03</span>
                  <span>Generate a structured Phase 3 plan grounded in retrieved evidence.</span>
                </li>
              </ol>
            </section>

            <QCSummary qc={qc} status={qcStatus} />
            <ThinkingPanel
              updates={thinking}
              active={phase === "qc-running" || phase === "plan-running"}
            />
          </aside>

          <section className="min-w-0">
            {phase === "idle" || phase === "qc-running" ? (
              <EmptyCenter
                phase={phase}
                title={phase === "qc-running" ? "Reviewing the literature" : "Your workspace is ready"}
                body={
                  phase === "qc-running"
                    ? "AccelP3 is checking PubMed evidence, extracting the structured context, and preparing the QC summary."
                    : "Run literature QC on your scientific question. Evidence and the eventual trial plan will appear here."
                }
              />
            ) : phase === "error" ? (
              <EmptyCenter
                phase={phase}
                title="The workflow needs attention"
                body={error || "An unexpected error interrupted the workflow."}
              />
            ) : centerView === "evidence" || !plan ? (
              qc ? (
                <EvidencePanel
                  references={qc.references}
                  qcContext={{
                    disease: qc.disease,
                    intervention: qc.intervention,
                    endpoint: qc.endpoint,
                  }}
                />
              ) : (
                <EmptyCenter
                  phase={phase}
                  title="No evidence to display yet"
                  body="Run literature QC to populate the evidence workspace."
                />
              )
            ) : (
              <PlanViewer
                plan={plan}
                references={references}
                revisionRounds={revisionRounds}
                review={review}
              />
            )}
          </section>

          <aside className="lg:sticky lg:top-20 lg:self-start">
            <WorkflowStatus
              steps={steps}
              references={references}
              hasPlan={hasPlan}
            />

            {logPath ? (
              <section className="panel mt-4 p-5">
                <div className="label-eyebrow mb-2">Run artifact</div>
                <div className="rounded-md border border-border bg-paper-elevated px-3 py-2 text-[12px] text-muted-foreground">
                  {logPath}
                </div>
              </section>
            ) : null}
          </aside>
        </div>

        <footer className="mt-12 border-t border-border pt-5 text-[11.5px] text-muted-foreground">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              AccelP3 is for research-planning support and does not replace
              clinical or regulatory judgment.
            </div>
            <div className="font-mono">v0.2 - live API workspace</div>
          </div>
        </footer>
      </main>
    </div>
  );
};

function EmptyCenter({
  phase,
  title,
  body,
}: {
  phase: Phase;
  title: string;
  body: string;
}) {
  const running = phase === "qc-running" || phase === "plan-running";
  return (
    <div className="panel-elevated flex min-h-[520px] flex-col items-center justify-center px-8 py-16 text-center">
      <div className="relative">
        <div className="flex h-14 w-14 items-center justify-center rounded-full border border-border bg-paper-elevated">
          <div
            className={`h-2.5 w-2.5 rounded-full ${
              running ? "animate-soft-pulse bg-primary" : "bg-muted-foreground/40"
            }`}
          />
        </div>
        {running ? (
          <div className="absolute inset-0 -m-3 animate-soft-pulse rounded-full border border-primary/20" />
        ) : null}
      </div>
      <h3 className="mt-5 font-display text-xl text-ink">{title}</h3>
      <p className="mt-2 max-w-md text-[13.5px] leading-relaxed text-muted-foreground">
        {body}
      </p>
    </div>
  );
}

export default Index;
