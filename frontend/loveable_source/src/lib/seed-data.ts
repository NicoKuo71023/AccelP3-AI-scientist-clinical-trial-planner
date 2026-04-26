export interface ThinkingUpdate {
  id: string;
  text: string;
  timestamp: string;
}

export interface Reference {
  id: string;
  pmid: string;
  title: string;
  source: string;
  year?: number;
  authors?: string;
  abstract: string;
  tags: string[];
  url: string;
}

export interface QCResult {
  disease: string;
  intervention: string;
  endpoint: string;
  noveltySignal: string;
  noveltyNote: string;
  references: Reference[];
}

export interface TrialEndpoint {
  name: string;
  definition: string;
  timepoint: string;
  analysisMethod: string;
  rationale: string;
  literatureSupport: string[];
  regulatoryPrecedent?: string | null;
}

export interface TrialPlan {
  title: string;
  phase: string;
  therapeuticArea: string;
  hypothesis: string;
  population: string;
  inclusionCriteria: string[];
  exclusionCriteria: string[];
  estimand: {
    population: string;
    variable: string;
    intercurrentEvents: string[];
    strategy: string;
    summaryMeasure: string;
  };
  treatmentArms: {
    name: string;
    dose: string;
    regimen: string;
    rationale: string;
  }[];
  randomizationScheme: string;
  blinding: string;
  primaryEndpoint: TrialEndpoint;
  secondaryEndpoints: TrialEndpoint[];
  sampleSize: {
    estimatedN: string;
    effectSizeAssumption: string;
    controlAssumption: string;
    alpha: string;
    power: string;
    dropoutCensoringAssumption: string;
    interimAnalysisAdjustment: string;
    subgroupOverEnrollment: string;
    rationale: string;
    literatureSupport: string[];
  };
  timeline: {
    name: string;
    duration: string;
    dependencies: string[];
  }[];
  analysisPopulations: string[];
  interimAnalysis?: {
    planned: boolean;
    timing: string;
    objective: string;
    alphaSpending: string;
    dsmb: string;
  } | null;
  missingDataStrategy: string;
  subgroupAnalyses: {
    subgroup: string;
    category: string;
    rationale: string;
  }[];
  visitSchedule: {
    visitName: string;
    window: string;
    procedures: string[];
  }[];
  budget: {
    entries: {
      label: string;
      amount: string;
    }[];
  };
  regulatory: {
    primaryMarkets: string[];
    pathway: string;
    notes: string[];
  };
  risks: {
    risk: string;
    probability: string;
    mitigation: string;
    contingency: string;
  }[];
  assumptions: string[];
  literatureBasis: {
    refId: string;
    citation: string;
    supports: string;
    keyFinding: string;
  }[];
}

export interface CriticFindingView {
  field: string;
  severity: string;
  issue: string;
  evidence?: string | null;
  suggestion: string;
  refIds: string[];
}

export interface ReviewSummary {
  verdict: "pass" | "revise" | "reject";
  criticalCount: number;
  importantCount: number;
  minorCount: number;
  scientificValidity: string;
  regulatoryReadiness: string;
  revisionInstructions?: string | null;
  findings: CriticFindingView[];
}

export const INITIAL_QUESTION =
  "Design a Phase 3 clinical trial for oseltamivir in influenza based on Phase 2 evidence showing improvement in time to alleviation of illness.";

export interface BackendReference {
  title: string;
  source: string;
  url: string;
  pmid?: string;
  abstract?: string;
  matched_query?: string;
}

export interface BackendPreviewResponse {
  intake: {
    disease: string;
    intervention: string;
    endpoint: string;
    phase2_report: string;
    target_phase: string;
  };
  literature_qc: {
    novelty_signal: string;
    references: BackendReference[];
  };
  log_path: string;
}

export interface BackendPlanResponse extends BackendPreviewResponse {
  trial_plan: {
    title: string;
    phase: string;
    therapeutic_area: string;
    hypothesis: string;
    population: string;
    inclusion_criteria: string[];
    exclusion_criteria: string[];
    estimand: {
      population: string;
      variable: string;
      intercurrent_events: string[];
      strategy: string;
      summary_measure: string;
    };
    treatment_arms: {
      name: string;
      dose: string;
      regimen: string;
      rationale: string;
    }[];
    randomization_scheme: string;
    blinding: string;
    primary_endpoint: {
      name: string;
      definition: string;
      timepoint: string;
      analysis_method: string;
      rationale: string;
      literature_support: string[];
      regulatory_precedent?: string | null;
    };
    secondary_endpoints: {
      name: string;
      definition: string;
      timepoint: string;
      analysis_method: string;
      rationale: string;
      literature_support: string[];
      regulatory_precedent?: string | null;
    }[];
    sample_size: {
      estimated_n: string;
      effect_size_assumption: string;
      control_assumption: string;
      alpha: string;
      power: string;
      dropout_censoring_assumption: string;
      interim_analysis_adjustment: string;
      subgroup_over_enrollment: string;
      rationale: string;
      literature_support: string[];
    };
    timeline: {
      name: string;
      duration: string;
      dependencies: string[];
    }[];
    analysis_populations: string[];
    interim_analysis?: {
      planned: boolean;
      timing: string;
      objective: string;
      alpha_spending: string;
      dsmb: string;
    } | null;
    missing_data_strategy: string;
    subgroup_analyses: {
      subgroup: string;
      category: string;
      rationale: string;
    }[];
    visit_schedule: {
      visit_name: string;
      window: string;
      procedures: string[];
    }[];
    budget: {
      site_startup: string;
      patient_procedures: string;
      central_lab: string;
      data_management: string;
      monitoring: string;
      regulatory: string;
      contingency: string;
    };
    regulatory_strategy: {
      primary_markets: string[];
      fda_pathway: string;
      ema_considerations: string;
      pmda_considerations: string;
      pediatric_plan: string;
      spa_or_scientific_advice: string;
    };
    risk_mitigation: {
      name: string;
      probability: string;
      mitigation: string;
      contingency: string;
    }[];
    assumptions: string[];
    literature_basis: {
      ref_id: string;
      citation: string;
      supports: string;
      key_finding: string;
    }[];
  };
  critic_output: {
    verdict: "pass" | "revise" | "reject";
    findings: {
      field: string;
      severity: string;
      issue: string;
      evidence?: string | null;
      suggestion: string;
      ref_ids: string[];
    }[];
    critical_count: number;
    important_count: number;
    minor_count: number;
    revision_instructions?: string | null;
    scientific_validity: string;
    regulatory_readiness: string;
  };
  revision_rounds: number;
}

const NOVELTY_COPY: Record<string, string> = {
  "not found":
    "Very limited directly matching prior work was retrieved, so this hypothesis may represent a less explored planning space.",
  "similar work exists":
    "Relevant prior studies exist, so the plan should be grounded in known endpoint definitions, comparator assumptions, and operational precedent.",
  "exact match found":
    "Very similar prior work was identified, so this plan should emphasize differentiation, updated evidence, and execution quality.",
};

function parseYear(source: string): number | undefined {
  const match = source.match(/\((\d{4})\)/);
  return match ? Number(match[1]) : undefined;
}

function titleCaseSignal(signal: string): string {
  return signal
    .split(/\s+/)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

function deriveTags(reference: BackendReference): string[] {
  const haystack = `${reference.title} ${reference.abstract ?? ""} ${reference.source}`.toLowerCase();
  const tags: string[] = [];

  if (haystack.includes("randomized")) tags.push("Randomized");
  if (haystack.includes("placebo")) tags.push("Placebo-controlled");
  if (haystack.includes("outpatient")) tags.push("Outpatient");
  if (haystack.includes("phase 3")) tags.push("Phase 3");
  if (haystack.includes("fda") || haystack.includes("guidance")) tags.push("Regulatory");
  if (haystack.includes("meta-analysis") || haystack.includes("systematic review") || haystack.includes("cochrane")) {
    tags.push("Review");
  }

  if (tags.length === 0) {
    tags.push("Evidence");
  }

  return tags.slice(0, 3);
}

export function mapPreviewToQC(preview: BackendPreviewResponse): QCResult {
  return {
    disease: preview.intake.disease,
    intervention: preview.intake.intervention,
    endpoint: preview.intake.endpoint,
    noveltySignal: titleCaseSignal(preview.literature_qc.novelty_signal),
    noveltyNote:
      NOVELTY_COPY[preview.literature_qc.novelty_signal] ??
      "Relevant prior evidence was retrieved and ranked for trial planning.",
    references: preview.literature_qc.references.map((reference, index) => ({
      id: reference.pmid || `ref-${index + 1}`,
      pmid: reference.pmid || "",
      title: reference.title,
      source: reference.source,
      year: parseYear(reference.source),
      authors: "",
      abstract: reference.abstract || "No abstract text was available from PubMed for this record.",
      tags: deriveTags(reference),
      url: reference.url,
    })),
  };
}

export function mapPlanResponse(result: BackendPlanResponse): {
  qc: QCResult;
  plan: TrialPlan;
  review: ReviewSummary;
  revisionRounds: number;
  logPath: string;
} {
  const plan = result.trial_plan;

  return {
    qc: mapPreviewToQC(result),
    plan: {
      title: plan.title,
      phase: plan.phase,
      therapeuticArea: plan.therapeutic_area,
      hypothesis: plan.hypothesis,
      population: plan.population,
      inclusionCriteria: plan.inclusion_criteria,
      exclusionCriteria: plan.exclusion_criteria,
      estimand: {
        population: plan.estimand.population,
        variable: plan.estimand.variable,
        intercurrentEvents: plan.estimand.intercurrent_events,
        strategy: plan.estimand.strategy,
        summaryMeasure: plan.estimand.summary_measure,
      },
      treatmentArms: plan.treatment_arms,
      randomizationScheme: plan.randomization_scheme,
      blinding: plan.blinding,
      primaryEndpoint: {
        name: plan.primary_endpoint.name,
        definition: plan.primary_endpoint.definition,
        timepoint: plan.primary_endpoint.timepoint,
        analysisMethod: plan.primary_endpoint.analysis_method,
        rationale: plan.primary_endpoint.rationale,
        literatureSupport: plan.primary_endpoint.literature_support,
        regulatoryPrecedent: plan.primary_endpoint.regulatory_precedent,
      },
      secondaryEndpoints: plan.secondary_endpoints.map((endpoint) => ({
        name: endpoint.name,
        definition: endpoint.definition,
        timepoint: endpoint.timepoint,
        analysisMethod: endpoint.analysis_method,
        rationale: endpoint.rationale,
        literatureSupport: endpoint.literature_support,
        regulatoryPrecedent: endpoint.regulatory_precedent,
      })),
      sampleSize: {
        estimatedN: plan.sample_size.estimated_n,
        effectSizeAssumption: plan.sample_size.effect_size_assumption,
        controlAssumption: plan.sample_size.control_assumption,
        alpha: plan.sample_size.alpha,
        power: plan.sample_size.power,
        dropoutCensoringAssumption: plan.sample_size.dropout_censoring_assumption,
        interimAnalysisAdjustment: plan.sample_size.interim_analysis_adjustment,
        subgroupOverEnrollment: plan.sample_size.subgroup_over_enrollment,
        rationale: plan.sample_size.rationale,
        literatureSupport: plan.sample_size.literature_support,
      },
      timeline: plan.timeline,
      analysisPopulations: plan.analysis_populations,
      interimAnalysis: plan.interim_analysis
        ? {
            planned: plan.interim_analysis.planned,
            timing: plan.interim_analysis.timing,
            objective: plan.interim_analysis.objective,
            alphaSpending: plan.interim_analysis.alpha_spending,
            dsmb: plan.interim_analysis.dsmb,
          }
        : null,
      missingDataStrategy: plan.missing_data_strategy,
      subgroupAnalyses: plan.subgroup_analyses,
      visitSchedule: plan.visit_schedule.map((visit) => ({
        visitName: visit.visit_name,
        window: visit.window,
        procedures: visit.procedures,
      })),
      budget: {
        entries: [
          { label: "Site startup", amount: plan.budget.site_startup },
          { label: "Patient procedures", amount: plan.budget.patient_procedures },
          { label: "Central lab", amount: plan.budget.central_lab },
          { label: "Data management", amount: plan.budget.data_management },
          { label: "Monitoring", amount: plan.budget.monitoring },
          { label: "Regulatory", amount: plan.budget.regulatory },
          { label: "Contingency", amount: plan.budget.contingency },
        ],
      },
      regulatory: {
        primaryMarkets: plan.regulatory_strategy.primary_markets,
        pathway: plan.regulatory_strategy.fda_pathway,
        notes: [
          plan.regulatory_strategy.ema_considerations,
          plan.regulatory_strategy.pmda_considerations,
          plan.regulatory_strategy.pediatric_plan,
          plan.regulatory_strategy.spa_or_scientific_advice,
        ].filter(Boolean),
      },
      risks: plan.risk_mitigation.map((risk) => ({
        risk: risk.name,
        probability: risk.probability,
        mitigation: risk.mitigation,
        contingency: risk.contingency,
      })),
      assumptions: plan.assumptions,
      literatureBasis: plan.literature_basis.map((item) => ({
        refId: item.ref_id,
        citation: item.citation,
        supports: item.supports,
        keyFinding: item.key_finding,
      })),
    },
    review: {
      verdict: result.critic_output.verdict,
      criticalCount: result.critic_output.critical_count,
      importantCount: result.critic_output.important_count,
      minorCount: result.critic_output.minor_count,
      scientificValidity: result.critic_output.scientific_validity,
      regulatoryReadiness: result.critic_output.regulatory_readiness,
      revisionInstructions: result.critic_output.revision_instructions,
      findings: result.critic_output.findings.map((finding) => ({
        field: finding.field,
        severity: finding.severity,
        issue: finding.issue,
        evidence: finding.evidence,
        suggestion: finding.suggestion,
        refIds: finding.ref_ids,
      })),
    },
    revisionRounds: result.revision_rounds,
    logPath: result.log_path,
  };
}
