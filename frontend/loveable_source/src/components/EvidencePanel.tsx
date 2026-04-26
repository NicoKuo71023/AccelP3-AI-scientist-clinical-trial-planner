import { useEffect, useMemo, useState } from "react";
import { ExternalLink, BookOpen, Search } from "lucide-react";
import { Input } from "@/components/ui/input";
import { StatusBadge } from "./StatusBadge";
import { cn } from "@/lib/utils";
import type { Reference } from "@/lib/seed-data";

interface EvidencePanelProps {
  references: Reference[];
  qcContext: { disease: string; intervention: string; endpoint: string };
}

export function EvidencePanel({ references, qcContext }: EvidencePanelProps) {
  const [selectedId, setSelectedId] = useState<string>(references[0]?.id ?? "");
  const [query, setQuery] = useState("");

  useEffect(() => {
    setSelectedId(references[0]?.id ?? "");
  }, [references]);

  const filtered = useMemo(
    () =>
      references.filter((reference) =>
        [
          reference.title,
          reference.source,
          reference.abstract,
          reference.tags.join(" "),
          reference.pmid,
        ]
          .join(" ")
          .toLowerCase()
          .includes(query.toLowerCase()),
      ),
    [query, references],
  );

  const selected = filtered.find((reference) => reference.id === selectedId) ?? filtered[0];

  return (
    <div className="panel-elevated overflow-hidden">
      <div className="border-b border-border bg-paper-elevated/60 px-6 py-5">
        <div className="flex items-center gap-2">
          <BookOpen className="h-3.5 w-3.5 text-primary" />
          <span className="label-eyebrow">Evidence library</span>
        </div>
        <h2 className="mt-1.5 font-display text-2xl text-ink">
          Literature supporting this trial
        </h2>
        <p className="mt-1.5 max-w-2xl text-[13.5px] leading-relaxed text-muted-foreground">
          Review the publications the workflow retrieved from PubMed before you
          finalize the Phase 3 design.
        </p>

        <div className="mt-4 flex flex-wrap gap-2">
          <StatusBadge variant="info">{qcContext.disease}</StatusBadge>
          <StatusBadge variant="info">{qcContext.intervention}</StatusBadge>
          <StatusBadge variant="info">{qcContext.endpoint}</StatusBadge>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,360px)_1fr]">
        <div className="border-b border-border lg:border-b-0 lg:border-r">
          <div className="p-3">
            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground" />
              <Input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Filter references"
                className="h-9 border-border bg-paper-elevated pl-8 text-[13px]"
              />
            </div>
          </div>

          <ul className="max-h-[620px] overflow-y-auto px-2 pb-3">
            {filtered.map((reference) => {
              const isActive = reference.id === selected?.id;
              return (
                <li key={reference.id}>
                  <button
                    onClick={() => setSelectedId(reference.id)}
                    className={cn(
                      "w-full rounded-md border px-3 py-3 text-left transition-colors",
                      isActive
                        ? "border-primary/30 bg-primary-soft/60"
                        : "border-transparent hover:bg-accent/60",
                    )}
                  >
                    <div className="flex flex-wrap items-center gap-2 text-[11px] text-muted-foreground">
                      <span className="font-medium text-ink-soft">{reference.source}</span>
                      {reference.year ? (
                        <>
                          <span>|</span>
                          <span>{reference.year}</span>
                        </>
                      ) : null}
                      {reference.pmid ? (
                        <>
                          <span>|</span>
                          <span className="font-mono">PMID {reference.pmid}</span>
                        </>
                      ) : null}
                    </div>
                    <div className="mt-1 line-clamp-2 text-[13px] font-medium leading-snug text-ink">
                      {reference.title}
                    </div>
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {reference.tags.map((tag) => (
                        <span
                          key={tag}
                          className="rounded bg-muted px-1.5 py-0.5 text-[10.5px] text-muted-foreground"
                        >
                          {tag}
                        </span>
                      ))}
                    </div>
                  </button>
                </li>
              );
            })}
          </ul>
        </div>

        <div className="bg-card p-6 lg:p-8">
          {selected ? (
            <article className="max-w-2xl animate-fade-in-up">
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[12px] text-muted-foreground">
                <span className="font-medium text-ink-soft">{selected.source}</span>
                {selected.year ? (
                  <>
                    <span>|</span>
                    <span>{selected.year}</span>
                  </>
                ) : null}
                {selected.pmid ? (
                  <>
                    <span>|</span>
                    <span className="font-mono">PMID {selected.pmid}</span>
                  </>
                ) : null}
              </div>

              <h3 className="mt-2 font-display text-xl leading-snug text-ink">
                {selected.title}
              </h3>

              {selected.authors ? (
                <p className="mt-1.5 text-[12.5px] text-muted-foreground">
                  {selected.authors}
                </p>
              ) : null}

              <div className="my-5 h-px bg-border/60" />

              <div className="label-eyebrow mb-2">Abstract</div>
              <p className="prose-research">
                {selected.abstract || "No abstract text was available for this record."}
              </p>

              <div className="mt-5 flex flex-wrap gap-1.5">
                {selected.tags.map((tag) => (
                  <StatusBadge key={tag} variant="neutral">
                    {tag}
                  </StatusBadge>
                ))}
              </div>

              {selected.url ? (
                <a
                  href={selected.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-6 inline-flex items-center gap-1.5 text-[12.5px] font-medium text-primary hover:underline"
                >
                  Open source record <ExternalLink className="h-3 w-3" />
                </a>
              ) : null}
            </article>
          ) : (
            <div className="flex min-h-[420px] items-center justify-center text-center text-[13px] text-muted-foreground">
              No references matched the current filter.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
