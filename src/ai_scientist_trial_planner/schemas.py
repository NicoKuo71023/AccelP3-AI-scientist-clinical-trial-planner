from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class HypothesisIntake(BaseModel):
    disease: str
    intervention: str
    endpoint: str
    phase2_report: str
    target_phase: str = "Phase 3"


class Reference(BaseModel):
    title: str
    source: str
    url: str
    pmid: str = ""
    abstract: str = ""
    matched_query: str = ""


class LiteratureQCResult(BaseModel):
    novelty_signal: str = Field(
        description="One of: not found, similar work exists, exact match found."
    )
    references: List[Reference] = Field(default_factory=list)


class LiteratureReference(BaseModel):
    ref_id: str
    citation: str
    supports: str
    key_finding: str


class Estimand(BaseModel):
    population: str
    variable: str
    intercurrent_events: List[str]
    strategy: str
    summary_measure: str


class TreatmentArm(BaseModel):
    name: str
    dose: str
    regimen: str
    rationale: str


class Endpoint(BaseModel):
    name: str
    definition: str
    timepoint: str
    analysis_method: str
    rationale: str
    literature_support: List[str] = Field(default_factory=list)
    regulatory_precedent: Optional[str] = None


class SampleSizeRationale(BaseModel):
    estimated_n: str
    effect_size_assumption: str
    control_assumption: str
    alpha: str
    power: str
    dropout_censoring_assumption: str
    interim_analysis_adjustment: str
    subgroup_over_enrollment: str
    rationale: str
    literature_support: List[str] = Field(default_factory=list)


class Milestone(BaseModel):
    name: str
    duration: str
    dependencies: List[str] = Field(default_factory=list)


class InterimAnalysis(BaseModel):
    planned: bool
    timing: str
    objective: str
    alpha_spending: str
    dsmb: str


class SubgroupAnalysis(BaseModel):
    subgroup: str
    category: str
    rationale: str


class Visit(BaseModel):
    visit_name: str
    window: str
    procedures: List[str] = Field(default_factory=list)


class BudgetBuckets(BaseModel):
    site_startup: str
    patient_procedures: str
    central_lab: str
    data_management: str
    monitoring: str
    regulatory: str
    contingency: str


class RegulatoryStrategy(BaseModel):
    primary_markets: List[str] = Field(default_factory=list)
    fda_pathway: str
    ema_considerations: str
    pmda_considerations: str
    pediatric_plan: str
    spa_or_scientific_advice: str


class Risk(BaseModel):
    name: str
    probability: str
    mitigation: str
    contingency: str


class TrialPlan(BaseModel):
    title: str
    phase: str
    therapeutic_area: str
    hypothesis: str

    population: str
    inclusion_criteria: List[str]
    exclusion_criteria: List[str]

    estimand: Estimand

    treatment_arms: List[TreatmentArm]
    randomization_scheme: str
    blinding: str

    primary_endpoint: Endpoint
    secondary_endpoints: List[Endpoint]

    sample_size: SampleSizeRationale

    timeline: List[Milestone]

    analysis_populations: List[str]
    interim_analysis: Optional[InterimAnalysis] = None
    missing_data_strategy: str
    subgroup_analyses: List[SubgroupAnalysis]

    visit_schedule: List[Visit]
    budget: BudgetBuckets

    regulatory_strategy: RegulatoryStrategy

    risk_mitigation: List[Risk]

    assumptions: List[str]
    literature_basis: List[LiteratureReference]


class Severity(str, Enum):
    CRITICAL = "critical"
    IMPORTANT = "important"
    MINOR = "minor"


class CriticFinding(BaseModel):
    field: str
    severity: Severity
    issue: str
    evidence: Optional[str] = None
    suggestion: str
    ref_ids: List[str] = Field(default_factory=list)


class CriticVerdict(str, Enum):
    PASS = "pass"
    REVISE = "revise"
    REJECT = "reject"


class CriticOutput(BaseModel):
    verdict: CriticVerdict
    findings: List[CriticFinding] = Field(default_factory=list)
    critical_count: int
    important_count: int
    minor_count: int
    revision_instructions: Optional[str] = None
    scientific_validity: str
    regulatory_readiness: str


class TrialPlanningResult(BaseModel):
    intake: HypothesisIntake
    literature_qc: LiteratureQCResult
    trial_plan: TrialPlan
    critic_output: CriticOutput
    revision_rounds: int
    log_path: str
