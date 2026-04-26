import { useMemo, useState } from "react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import {
  AlertTriangle,
  Calendar,
  ChevronDown,
  ClipboardList,
  DollarSign,
  Microscope,
  Scale,
  Shield,
  Target,
  Users,
} from "lucide-react";
import { StatusBadge } from "./StatusBadge";
import { cn } from "@/lib/utils";
import type { ReviewSummary, TrialPlan } from "@/lib/seed-data";

interface PlanViewerProps {
  plan: TrialPlan;
  references: number;
  revisionRounds: number;
  review: ReviewSummary | null;
}

const PlanCard = ({
  icon: Icon,
  title,
  children,
}: {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  children: React.ReactNode;
}) => (
  <div className="rounded-md border border-border bg-paper-elevated p-5">
    <div className="mb-3 flex items-center gap-2">
      <Icon className="h-3.5 w-3.5 text-primary" />
      <h4 className="font-display text-[14px] text-ink">{title}</h4>
    </div>
    {children}
  </div>
);

const KV = ({ label, value }: { label: string; value: string | React.ReactNode }) => (
  <div className="flex items-start justify-between gap-3 py-1.5">
    <span className="text-[12px] text-muted-foreground">{label}</span>
    <span className="text-right text-[13px] font-medium text-ink">{value}</span>
  </div>
);

function verdictVariant(verdict: string | undefined) {
  if (verdict === "pass") return "success";
  if (verdict === "revise") return "warning";
  if (verdict === "reject") return "warning";
  return "neutral";
}

function verdictLabel(verdict: string | undefined) {
  if (!verdict) return "In review";
  return verdict.charAt(0).toUpperCase() + verdict.slice(1);
}

export function PlanViewer({
  plan,
  references,
  revisionRounds,
  review,
}: PlanViewerProps) {
  const [reviewOpen, setReviewOpen] = useState(false);

  const timelineSummary = useMemo(() => {
    if (plan.timeline.length === 0) return "Not specified";
    return plan.timeline.map((item) => `${item.name}: ${item.duration}`).join(" | ");
  }, [plan.timeline]);

  return (
    <div className="panel-elevated overflow-hidden">
      <div className="border-b border-border bg-paper-elevated/60 px-6 py-6 lg:px-8">
        <div className="flex flex-wrap items-center gap-2">
          <span className="label-eyebrow">Trial protocol</span>
          <StatusBadge variant="success" dot>
            Draft ready
          </StatusBadge>
          <StatusBadge variant={verdictVariant(review?.verdict)}>
            Internal review: {verdictLabel(review?.verdict)}
          </StatusBadge>
        </div>
        <h2 className="mt-2 font-display text-2xl leading-tight text-ink lg:text-[26px]">
          {plan.title}
        </h2>
        <p className="mt-2 max-w-3xl text-[13.5px] leading-relaxed text-muted-foreground">
          {plan.hypothesis}
        </p>

        <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {[
            { label: "Phase", value: plan.phase },
            { label: "Population", value: plan.population },
            { label: "References", value: `${references}` },
            { label: "Revision rounds", value: `${revisionRounds}` },
            { label: "Timeline", value: timelineSummary },
            { label: "Budget", value: plan.budget.entries[0]?.amount ?? "TBD" },
          ].map((summary) => (
            <div
              key={summary.label}
              className="rounded-md border border-border bg-card px-3 py-2.5"
            >
              <div className="label-eyebrow">{summary.label}</div>
              <div className="mt-0.5 line-clamp-2 font-display text-[15px] text-ink">
                {summary.value}
              </div>
            </div>
          ))}
        </div>
      </div>

      <Tabs defaultValue="overview" className="px-6 py-6 lg:px-8">
        <TabsList className="h-auto w-full justify-start gap-1 rounded-md border border-border bg-paper-elevated p-1">
          {[
            { value: "overview", label: "Overview" },
            { value: "estimand", label: "Estimand" },
            { value: "endpoints", label: "Endpoints & Statistics" },
            { value: "operations", label: "Operations" },
            { value: "regulatory", label: "Regulatory & Risk" },
          ].map((tab) => (
            <TabsTrigger
              key={tab.value}
              value={tab.value}
              className="rounded px-3 py-1.5 text-[12.5px] font-medium text-muted-foreground data-[state=active]:bg-card data-[state=active]:text-ink data-[state=active]:shadow-soft"
            >
              {tab.label}
            </TabsTrigger>
          ))}
        </TabsList>

        <TabsContent value="overview" className="mt-5 space-y-4">
          <PlanCard icon={Users} title="Population">
            <p className="prose-research">{plan.population}</p>
          </PlanCard>

          <div className="grid gap-4 lg:grid-cols-2">
            <PlanCard icon={ClipboardList} title="Inclusion criteria">
              <ul className="space-y-1.5 text-[13px] text-ink">
                {plan.inclusionCriteria.map((criterion) => (
                  <li key={criterion} className="flex gap-2">
                    <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-primary" />
                    <span>{criterion}</span>
                  </li>
                ))}
              </ul>
            </PlanCard>

            <PlanCard icon={ClipboardList} title="Exclusion criteria">
              <ul className="space-y-1.5 text-[13px] text-ink">
                {plan.exclusionCriteria.map((criterion) => (
                  <li key={criterion} className="flex gap-2">
                    <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-[hsl(var(--warning))]" />
                    <span>{criterion}</span>
                  </li>
                ))}
              </ul>
            </PlanCard>
          </div>

          <PlanCard icon={Microscope} title="Treatment arms">
            <div className="grid gap-3 sm:grid-cols-2">
              {plan.treatmentArms.map((arm) => (
                <div key={arm.name} className="rounded-md border border-border bg-card p-4">
                  <h5 className="font-display text-[14px] text-ink">{arm.name}</h5>
                  <p className="mt-1 text-[12.5px] text-muted-foreground">{arm.dose}</p>
                  <p className="mt-1.5 text-[13px] text-ink-soft">{arm.regimen}</p>
                  <p className="mt-2 text-[12.5px] leading-relaxed text-muted-foreground">
                    {arm.rationale}
                  </p>
                </div>
              ))}
            </div>
          </PlanCard>

          <PlanCard icon={Microscope} title="Literature basis">
            <div className="space-y-3">
              {plan.literatureBasis.map((item) => (
                <div key={item.refId} className="rounded-md border border-border bg-card p-3.5">
                  <div className="flex items-center justify-between gap-3">
                    <div className="font-mono text-[11px] text-muted-foreground">
                      {item.refId}
                    </div>
                    <div className="text-[11px] uppercase tracking-wide text-muted-foreground">
                      {item.supports}
                    </div>
                  </div>
                  <div className="mt-1.5 text-[13px] font-medium text-ink">
                    {item.citation}
                  </div>
                  <div className="mt-1.5 text-[12.5px] leading-relaxed text-muted-foreground">
                    {item.keyFinding}
                  </div>
                </div>
              ))}
            </div>
          </PlanCard>
        </TabsContent>

        <TabsContent value="estimand" className="mt-5 space-y-4">
          <PlanCard icon={Scale} title="Estimand summary">
            <p className="prose-research">{plan.estimand.summaryMeasure}</p>
          </PlanCard>

          <div className="grid gap-4 lg:grid-cols-2">
            <PlanCard icon={Target} title="Components">
              <KV label="Population" value={plan.estimand.population} />
              <div className="h-px bg-border/60" />
              <KV label="Variable" value={plan.estimand.variable} />
              <div className="h-px bg-border/60" />
              <KV label="Strategy" value={plan.estimand.strategy} />
            </PlanCard>

            <PlanCard icon={Shield} title="Intercurrent events">
              <ul className="space-y-1.5 text-[13px] text-ink">
                {plan.estimand.intercurrentEvents.map((event) => (
                  <li key={event} className="flex gap-2">
                    <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-primary" />
                    <span>{event}</span>
                  </li>
                ))}
              </ul>
            </PlanCard>
          </div>
        </TabsContent>

        <TabsContent value="endpoints" className="mt-5 space-y-4">
          <PlanCard icon={Target} title={plan.primaryEndpoint.name}>
            <div className="space-y-3">
              <p className="prose-research">{plan.primaryEndpoint.definition}</p>
              <KV label="Timepoint" value={plan.primaryEndpoint.timepoint} />
              <KV label="Analysis method" value={plan.primaryEndpoint.analysisMethod} />
              <KV
                label="Regulatory precedent"
                value={plan.primaryEndpoint.regulatoryPrecedent || "Not specified"}
              />
              <div className="rounded-md border border-border bg-card p-3.5">
                <div className="label-eyebrow mb-1">Rationale</div>
                <p className="text-[13px] leading-relaxed text-ink">
                  {plan.primaryEndpoint.rationale}
                </p>
              </div>
            </div>
          </PlanCard>

          <PlanCard icon={Target} title="Secondary endpoints">
            <div className="space-y-3">
              {plan.secondaryEndpoints.map((endpoint) => (
                <div key={endpoint.name} className="rounded-md border border-border bg-card p-3.5">
                  <div className="font-medium text-ink">{endpoint.name}</div>
                  <div className="mt-1 text-[12.5px] leading-relaxed text-muted-foreground">
                    {endpoint.definition}
                  </div>
                  <div className="mt-2 grid gap-1 text-[12px] text-ink-soft">
                    <div>Timepoint: {endpoint.timepoint}</div>
                    <div>Analysis: {endpoint.analysisMethod}</div>
                  </div>
                </div>
              ))}
            </div>
          </PlanCard>

          <PlanCard icon={Scale} title="Sample size and assumptions">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <KVStat label="Estimated N" value={plan.sampleSize.estimatedN} />
              <KVStat label="Alpha" value={plan.sampleSize.alpha} />
              <KVStat label="Power" value={plan.sampleSize.power} />
              <KVStat
                label="Dropout / censoring"
                value={plan.sampleSize.dropoutCensoringAssumption}
              />
            </div>
            <div className="mt-4 space-y-3 rounded-md border border-border bg-card p-3.5">
              <p className="text-[13px] leading-relaxed text-ink">
                {plan.sampleSize.rationale}
              </p>
              <KV label="Effect size" value={plan.sampleSize.effectSizeAssumption} />
              <KV label="Control assumption" value={plan.sampleSize.controlAssumption} />
              <KV
                label="Interim adjustment"
                value={plan.sampleSize.interimAnalysisAdjustment}
              />
              <KV
                label="Subgroup over-enrollment"
                value={plan.sampleSize.subgroupOverEnrollment}
              />
            </div>
          </PlanCard>
        </TabsContent>

        <TabsContent value="operations" className="mt-5 space-y-4">
          <PlanCard icon={Calendar} title="Timeline milestones">
            <div className="space-y-3">
              {plan.timeline.map((milestone) => (
                <div key={milestone.name} className="rounded-md border border-border bg-card p-3.5">
                  <div className="flex items-center justify-between gap-3">
                    <div className="font-medium text-ink">{milestone.name}</div>
                    <StatusBadge variant="neutral">{milestone.duration}</StatusBadge>
                  </div>
                  {milestone.dependencies.length > 0 ? (
                    <div className="mt-2 text-[12.5px] text-muted-foreground">
                      Depends on: {milestone.dependencies.join(", ")}
                    </div>
                  ) : null}
                </div>
              ))}
            </div>
          </PlanCard>

          <PlanCard icon={Calendar} title="Visit schedule">
            <div className="overflow-hidden rounded-md border border-border">
              <table className="w-full text-[13px]">
                <thead className="bg-card">
                  <tr className="text-left">
                    <th className="px-3 py-2 font-medium text-muted-foreground">Visit</th>
                    <th className="px-3 py-2 font-medium text-muted-foreground">Window</th>
                    <th className="px-3 py-2 font-medium text-muted-foreground">Procedures</th>
                  </tr>
                </thead>
                <tbody>
                  {plan.visitSchedule.map((visit, index) => (
                    <tr
                      key={visit.visitName}
                      className={cn(
                        "border-t border-border/70",
                        index % 2 === 1 ? "bg-card/40" : "",
                      )}
                    >
                      <td className="px-3 py-2 font-medium text-ink">{visit.visitName}</td>
                      <td className="px-3 py-2 font-mono text-[12px] text-muted-foreground">
                        {visit.window}
                      </td>
                      <td className="px-3 py-2 text-ink">
                        {visit.procedures.join(", ")}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </PlanCard>

          <PlanCard icon={DollarSign} title="Budget snapshot">
            <div className="space-y-2.5">
              {plan.budget.entries.map((entry) => (
                <div
                  key={entry.label}
                  className="flex items-center justify-between gap-3 rounded-md border border-border bg-card px-3 py-2.5"
                >
                  <span className="text-[13px] text-ink">{entry.label}</span>
                  <span className="font-mono text-[12px] text-muted-foreground">
                    {entry.amount}
                  </span>
                </div>
              ))}
            </div>
          </PlanCard>
        </TabsContent>

        <TabsContent value="regulatory" className="mt-5 space-y-4">
          <PlanCard icon={Shield} title="Regulatory strategy">
            <p className="prose-research">{plan.regulatory.pathway}</p>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {plan.regulatory.primaryMarkets.map((agency) => (
                <StatusBadge key={agency} variant="info">
                  {agency}
                </StatusBadge>
              ))}
            </div>
            <ul className="mt-4 space-y-1.5 text-[13px] text-ink">
              {plan.regulatory.notes.map((note) => (
                <li key={note} className="flex gap-2">
                  <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-primary" />
                  <span>{note}</span>
                </li>
              ))}
            </ul>
          </PlanCard>

          <PlanCard icon={AlertTriangle} title="Risks and mitigations">
            <div className="space-y-2.5">
              {plan.risks.map((risk) => (
                <div key={risk.risk} className="rounded-md border border-border bg-card p-3.5">
                  <div className="flex items-start justify-between gap-3">
                    <div className="text-[13px] font-medium text-ink">{risk.risk}</div>
                    <StatusBadge variant="warning">{risk.probability}</StatusBadge>
                  </div>
                  <p className="mt-1 text-[12.5px] leading-relaxed text-muted-foreground">
                    <span className="font-medium text-ink-soft">Mitigation:</span>{" "}
                    {risk.mitigation}
                  </p>
                  <p className="mt-1 text-[12.5px] leading-relaxed text-muted-foreground">
                    <span className="font-medium text-ink-soft">Contingency:</span>{" "}
                    {risk.contingency}
                  </p>
                </div>
              ))}
            </div>
          </PlanCard>

          <Collapsible open={reviewOpen} onOpenChange={setReviewOpen}>
            <div className="rounded-md border border-border bg-paper-elevated">
              <CollapsibleTrigger className="flex w-full items-center justify-between px-5 py-3.5 text-left">
                <div className="flex flex-wrap items-center gap-2.5">
                  <span className="label-eyebrow">Internal review</span>
                  <StatusBadge variant={verdictVariant(review?.verdict)}>
                    {verdictLabel(review?.verdict)}
                  </StatusBadge>
                  <span className="text-[12px] text-muted-foreground">
                    {revisionRounds} revision round{revisionRounds === 1 ? "" : "s"}
                  </span>
                </div>
                <ChevronDown
                  className={cn(
                    "h-4 w-4 text-muted-foreground transition-transform",
                    reviewOpen && "rotate-180",
                  )}
                />
              </CollapsibleTrigger>
              <CollapsibleContent className="border-t border-border px-5 py-4">
                {review ? (
                  <div className="space-y-3">
                    <div className="grid gap-3 sm:grid-cols-3">
                      <KVStat label="Critical" value={`${review.criticalCount}`} />
                      <KVStat label="Important" value={`${review.importantCount}`} />
                      <KVStat label="Minor" value={`${review.minorCount}`} />
                    </div>
                    <div className="rounded-md border border-border bg-card p-3.5">
                      <div className="label-eyebrow mb-1">Scientific validity</div>
                      <p className="text-[13px] leading-relaxed text-ink">
                        {review.scientificValidity}
                      </p>
                    </div>
                    <div className="rounded-md border border-border bg-card p-3.5">
                      <div className="label-eyebrow mb-1">Regulatory readiness</div>
                      <p className="text-[13px] leading-relaxed text-ink">
                        {review.regulatoryReadiness}
                      </p>
                    </div>
                    {review.findings.length > 0 ? (
                      <div className="space-y-2">
                        {review.findings.map((finding) => (
                          <div
                            key={`${finding.field}-${finding.issue}`}
                            className="rounded-md border border-border bg-card p-3.5"
                          >
                            <div className="flex flex-wrap items-center gap-2">
                              <StatusBadge variant="neutral">
                                {finding.severity}
                              </StatusBadge>
                              <span className="font-mono text-[11px] text-muted-foreground">
                                {finding.field}
                              </span>
                            </div>
                            <div className="mt-2 text-[13px] text-ink">{finding.issue}</div>
                            <div className="mt-1 text-[12.5px] text-muted-foreground">
                              {finding.suggestion}
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : null}
                  </div>
                ) : (
                  <div className="text-[13px] text-muted-foreground">
                    Review details will appear after the plan is generated.
                  </div>
                )}
              </CollapsibleContent>
            </div>
          </Collapsible>
        </TabsContent>
      </Tabs>
    </div>
  );
}

function KVStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md border border-border bg-card px-3 py-2.5">
      <div className="label-eyebrow">{label}</div>
      <div className="mt-0.5 font-display text-lg text-ink">{value}</div>
    </div>
  );
}
