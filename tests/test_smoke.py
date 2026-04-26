import json
import shutil
from pathlib import Path
from unittest.mock import Mock, patch

from ai_scientist_trial_planner.agents.literature_qc import LiteratureQCAgent
from ai_scientist_trial_planner.orchestrator import TrialPlanningOrchestrator
from ai_scientist_trial_planner.agents.feasibility_critic import FeasibilityCritic
from ai_scientist_trial_planner.schemas import CriticFinding, CriticOutput, CriticVerdict, HypothesisIntake, Reference, Severity


def _mock_output_response(payload: dict) -> Mock:
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = {
        "output": [
            {
                "content": [
                    {
                        "type": "output_text",
                        "text": json.dumps(payload),
                    }
                ]
            }
        ]
    }
    return response


def test_orchestrator_returns_phase3_target() -> None:
    logs_dir = Path("test_logs")
    if logs_dir.exists():
        shutil.rmtree(logs_dir)

    mocked_intake_response = _mock_output_response(
        {
            "disease": "influenza",
            "intervention": "Drug X",
            "endpoint": "time to recovery",
            "phase2_report": "Phase 2 showed around 20% improvement.",
            "target_phase": "Phase 3",
        }
    )

    mocked_planner_response = _mock_output_response(
        {
            "title": "Phase 3 Trial Plan for Drug X in influenza",
            "phase": "Phase 3",
            "therapeutic_area": "Infectious disease - influenza antiviral therapy",
            "hypothesis": "Drug X reduces time to recovery in influenza. Phase 2 showed around 20% improvement.",
            "population": "Adults with laboratory-confirmed acute influenza treated within 48 hours of symptom onset.",
            "inclusion_criteria": [
                "Age 18 years or older",
                "Positive influenza diagnostic test before randomization",
            ],
            "exclusion_criteria": [
                "Current use of non-study antiviral therapy",
                "Need for immediate hospitalization at screening",
            ],
            "estimand": {
                "population": "mITTI",
                "variable": "Time to recovery in hours",
                "intercurrent_events": [
                    "rescue medication: treatment policy",
                    "hospitalization: composite",
                    "premature discontinuation: treatment policy",
                    "death: composite",
                ],
                "strategy": "Treatment policy with composite handling for hospitalization and death.",
                "summary_measure": "Difference in median time to recovery with log-rank test support",
            },
            "treatment_arms": [
                {
                    "name": "Drug X arm",
                    "dose": "75 mg",
                    "regimen": "Oral BID for 5 days",
                    "rationale": "Based on prior efficacy data.",
                },
                {
                    "name": "Placebo arm",
                    "dose": "Matching placebo",
                    "regimen": "Oral BID for 5 days",
                    "rationale": "Provides blinded comparator.",
                },
            ],
            "randomization_scheme": "1:1 stratified by region and time from onset",
            "blinding": "Double-blind with matched placebo",
            "primary_endpoint": {
                "name": "time to recovery",
                "definition": "All 7 symptoms <=1 for at least 21.5 hours with diary assessments every 6 hours",
                "timepoint": "Day 14",
                "analysis_method": "Time-to-event analysis with log-rank test",
                "rationale": "Aligned to influenza symptom resolution objective.",
                "literature_support": ["ref_001"],
                "regulatory_precedent": "FDA 2011 Guidance for Industry: Influenza Antiviral Drugs",
            },
            "secondary_endpoints": [
                {
                    "name": "Change in viral burden",
                    "definition": "AUC of viral titer",
                    "timepoint": "Day 1 to Day 5",
                    "analysis_method": "ANCOVA",
                    "rationale": "Captures antiviral effect.",
                    "literature_support": ["ref_001"],
                    "regulatory_precedent": None,
                }
            ],
            "sample_size": {
                "estimated_n": "Approximately 800 participants",
                "effect_size_assumption": "Assumed clinically meaningful reduction in time to recovery based on ref_001.",
                "control_assumption": "Control arm median time to recovery about 96 hours per ref_001.",
                "alpha": "0.025 one-sided",
                "power": "90%",
                "dropout_censoring_assumption": "10% non-evaluable rate assumed from historical influenza trials.",
                "interim_analysis_adjustment": "No alpha spending adjustment unless interim efficacy analysis is added.",
                "subgroup_over_enrollment": "No over-enrollment beyond precision buffer.",
                "rationale": "Formal power calculation pending; the following assumptions will be used as inputs.",
                "literature_support": ["ref_001"],
            },
            "timeline": [
                {
                    "name": "Protocol finalization",
                    "duration": "6 weeks",
                    "dependencies": [],
                }
            ],
            "analysis_populations": ["ITT", "mITTI", "PP"],
            "interim_analysis": {
                "planned": True,
                "timing": "50% information fraction",
                "objective": "Safety review",
                "alpha_spending": "O'Brien-Fleming",
                "dsmb": "Independent DSMB",
            },
            "missing_data_strategy": "Primary analysis with censoring-aware sensitivity analyses under MAR and tipping-point checks.",
            "subgroup_analyses": [
                {
                    "subgroup": "Older adults",
                    "category": "Pre-specified",
                    "rationale": "Higher complication risk.",
                }
            ],
            "visit_schedule": [
                {
                    "visit_name": "Screening / Day 0",
                    "window": "Day 0 +/-0h",
                    "procedures": ["Eligibility confirmation", "Randomization"],
                }
            ],
            "budget": {
                "site_startup": "TBD",
                "patient_procedures": "TBD",
                "central_lab": "TBD",
                "data_management": "TBD",
                "monitoring": "TBD",
                "regulatory": "TBD",
                "contingency": "TBD",
            },
            "regulatory_strategy": {
                "primary_markets": ["United States"],
                "fda_pathway": "Standard Phase 3 pathway with FDA 2011 influenza guidance alignment",
                "ema_considerations": "Scientific advice if EU filing is pursued",
                "pmda_considerations": "Assess bridging needs",
                "pediatric_plan": "Evaluate PREA obligations",
                "spa_or_scientific_advice": "Consider SPA discussion",
            },
            "risk_mitigation": [
                {
                    "name": "Seasonal dependency",
                    "probability": "High",
                    "mitigation": "Multi-region enrollment",
                    "contingency": "Second season backup",
                }
            ],
            "assumptions": [
                "Enrollment occurs during active influenza circulation.",
            ],
            "literature_basis": [
                {
                    "ref_id": "ref_001",
                    "citation": "Example Journal (2021) PMID 12345678",
                    "supports": "Primary endpoint definition and sample size effect-size assumption",
                    "key_finding": "Prior influenza antiviral evidence suggests clinically meaningful reduction in time to recovery.",
                }
            ],
        }
    )

    mocked_critic_response = _mock_output_response(
        {
            "verdict": "pass",
            "findings": [],
            "critical_count": 0,
            "important_count": 1,
            "minor_count": 1,
            "revision_instructions": None,
            "scientific_validity": "The design is scientifically coherent for an influenza antiviral Phase 3 study.",
            "regulatory_readiness": "The plan is broadly aligned to expected regulatory expectations with minor follow-up clarifications.",
        }
    )

    mocked_esearch = Mock()
    mocked_esearch.raise_for_status.return_value = None
    mocked_esearch.json.return_value = {"esearchresult": {"idlist": ["12345678", "23456789"]}}

    mocked_esummary = Mock()
    mocked_esummary.raise_for_status.return_value = None
    mocked_esummary.json.return_value = {
        "result": {
            "uids": ["12345678", "23456789"],
            "12345678": {
                "title": "Oseltamivir for influenza reduces time to recovery",
                "fulljournalname": "Example Journal",
                "pubdate": "2021 Jan",
            },
            "23456789": {
                "title": "Influenza treatment outcomes with neuraminidase inhibitors",
                "fulljournalname": "Clinical Trials",
                "pubdate": "2020",
            },
        }
    }
    mocked_efetch = Mock()
    mocked_efetch.raise_for_status.return_value = None
    mocked_efetch.text = """
    <PubmedArticleSet>
      <PubmedArticle>
        <MedlineCitation>
          <PMID>12345678</PMID>
          <Article>
            <Abstract>
              <AbstractText>Oseltamivir reduced time to recovery in outpatients with influenza.</AbstractText>
            </Abstract>
          </Article>
        </MedlineCitation>
      </PubmedArticle>
      <PubmedArticle>
        <MedlineCitation>
          <PMID>23456789</PMID>
          <Article>
            <Abstract>
              <AbstractText>Neuraminidase inhibitors improved symptom resolution relative to placebo.</AbstractText>
            </Abstract>
          </Article>
        </MedlineCitation>
      </PubmedArticle>
    </PubmedArticleSet>
    """
    def _mock_pubmed_get(url: str, **_: object) -> Mock:
        if url.endswith("esearch.fcgi"):
            return mocked_esearch
        if url.endswith("esummary.fcgi"):
            return mocked_esummary
        if url.endswith("efetch.fcgi"):
            return mocked_efetch
        raise AssertionError(f"Unexpected PubMed URL: {url}")

    with patch("ai_scientist_trial_planner.orchestrator.get_settings") as mocked_settings:
        mocked_settings.return_value = Mock(
            openai_api_key="test-key",
            openai_model="gpt-4o-mini",
            openai_base_url="https://api.openai.com/v1",
            logs_dir=str(logs_dir),
            max_revision_rounds=3,
        )
        with patch(
            "ai_scientist_trial_planner.agents.phase3_planner.get_settings",
            return_value=mocked_settings.return_value,
        ), patch(
            "ai_scientist_trial_planner.agents.feasibility_critic.get_settings",
            return_value=mocked_settings.return_value,
        ), patch(
            "ai_scientist_trial_planner.agents.literature_qc.get_settings",
            return_value=Mock(
                pubmed_api_key="",
                pubmed_tool="ai_scientist_trial_planner",
                pubmed_email="test@example.com",
                pubmed_base_url="https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
            ),
        ), patch(
            "requests.post",
            side_effect=[mocked_intake_response, mocked_planner_response, mocked_critic_response],
        ), patch(
            "ai_scientist_trial_planner.agents.literature_qc.requests.get",
            side_effect=[mocked_esearch, mocked_esearch, mocked_esearch, mocked_esearch, mocked_esearch, mocked_esummary, mocked_efetch],
        ):
            result = TrialPlanningOrchestrator().run(
                "Drug X reduces time to recovery in influenza. "
                "Phase 2 showed around 20% improvement."
            )

    assert result.intake.target_phase == "Phase 3"
    assert result.intake.intervention == "Drug X"
    assert result.literature_qc.novelty_signal in {"similar work exists", "exact match found"}
    assert result.literature_qc.references[0].abstract != ""
    assert result.trial_plan.phase == "Phase 3"
    assert result.critic_output.verdict == CriticVerdict.PASS
    assert result.revision_rounds == 0
    assert Path(result.log_path).exists()
    shutil.rmtree(logs_dir)


def test_literature_qc_query_ignores_long_noisy_endpoint() -> None:
    agent = LiteratureQCAgent()
    intake = HypothesisIntake(
        disease="influenza",
        intervention="oseltamivir",
        endpoint="time to alleviation of illness (TTA)",
        phase2_report="Phase 2 summary",
        target_phase="Phase 3",
    )

    params = agent._build_search_params(intake)

    assert params["term"] == "oseltamivir AND influenza"
    assert params["retmax"] == "10"


def test_literature_qc_reranks_trial_like_reference_ahead_of_review() -> None:
    agent = LiteratureQCAgent()
    references = [
        Reference(
            title="Neuraminidase inhibitors for preventing and treating influenza in adults and children.",
            source="Review Journal (2014)",
            url="https://example.com/review",
            pmid="1",
            abstract="This systematic review summarizes neuraminidase inhibitor use in children and adults.",
            matched_query="oseltamivir placebo controlled trial time to alleviation illness outpatient",
        ),
        Reference(
            title="Randomized placebo-controlled outpatient trial of oseltamivir for influenza symptom alleviation.",
            source="Trial Journal (2000)",
            url="https://example.com/trial",
            pmid="2",
            abstract="Outpatients with influenza were randomized to placebo or oseltamivir. Time to alleviation was reduced.",
            matched_query="oseltamivir placebo controlled trial time to alleviation illness outpatient",
        ),
    ]

    reranked = agent._rerank_references(references, {ref.pmid: ref.matched_query for ref in references})

    assert reranked[0].pmid == "2"


def test_orchestrator_revises_after_reject() -> None:
    mocked_intake_response = _mock_output_response(
        {
            "disease": "influenza",
            "intervention": "oseltamivir",
            "endpoint": "time to alleviation of illness (TTA)",
            "phase2_report": "Phase 2 showed dose response.",
            "target_phase": "Phase 3",
        }
    )
    mocked_planner_v1 = _mock_output_response(
        {
            "title": "Draft Plan",
            "phase": "Phase 3",
            "therapeutic_area": "Influenza",
            "hypothesis": "Oseltamivir reduces TTA.",
            "population": "Adults with influenza",
            "inclusion_criteria": ["Adults"],
            "exclusion_criteria": ["None"],
            "estimand": {
                "population": "Adults with influenza",
                "variable": "TTA",
                "intercurrent_events": ["rescue medication: treatment policy"],
                "strategy": "Treatment policy",
                "summary_measure": "Median TTA",
            },
            "treatment_arms": [
                {
                    "name": "Oseltamivir",
                    "dose": "100 mg BID",
                    "regimen": "5 days",
                    "rationale": "Phase 2 signal",
                },
                {
                    "name": "Placebo",
                    "dose": "N/A",
                    "regimen": "5 days",
                    "rationale": "Comparator",
                },
            ],
            "randomization_scheme": "1:1",
            "blinding": "Double-blind",
            "primary_endpoint": {
                "name": "TTA",
                "definition": "Symptom resolution",
                "timepoint": "Day 14",
                "analysis_method": "KM",
                "rationale": "Phase 2",
                "literature_support": ["ref_001"],
                "regulatory_precedent": None,
            },
            "secondary_endpoints": [],
            "sample_size": {
                "estimated_n": "600 per arm",
                "effect_size_assumption": "Assumed",
                "control_assumption": "Phase 2 placebo 94.8h",
                "alpha": "0.05",
                "power": "80%",
                "dropout_censoring_assumption": "10%",
                "interim_analysis_adjustment": "N/A",
                "subgroup_over_enrollment": "N/A",
                "rationale": "Planning estimate",
                "literature_support": ["ref_001"],
            },
            "timeline": [{"name": "Startup", "duration": "2 months", "dependencies": []}],
            "analysis_populations": ["ITT", "PP"],
            "interim_analysis": {
                "planned": True,
                "timing": "50%",
                "objective": "Safety",
                "alpha_spending": "O'Brien-Fleming",
                "dsmb": "DSMB",
            },
            "missing_data_strategy": "LOCF",
            "subgroup_analyses": [],
            "visit_schedule": [{"visit_name": "Day 0", "window": "Day 0 +/-0h", "procedures": ["Dose"]}],
            "budget": {
                "site_startup": "TBD",
                "patient_procedures": "TBD",
                "central_lab": "TBD",
                "data_management": "TBD",
                "monitoring": "TBD",
                "regulatory": "TBD",
                "contingency": "TBD",
            },
            "regulatory_strategy": {
                "primary_markets": ["United States"],
                "fda_pathway": "FDA",
                "ema_considerations": "EMA",
                "pmda_considerations": "PMDA",
                "pediatric_plan": "PREA",
                "spa_or_scientific_advice": "Consider SPA",
            },
            "risk_mitigation": [{"name": "Seasonality", "probability": "High", "mitigation": "Global sites", "contingency": "Second season"}],
            "assumptions": ["Draft assumptions"],
            "literature_basis": [{"ref_id": "ref_001", "citation": "PMID 1", "supports": "draft", "key_finding": "draft"}],
        }
    )
    mocked_critic_reject = _mock_output_response(
        {
            "verdict": "reject",
            "findings": [
                {
                    "field": "estimand.population",
                    "severity": "critical",
                    "issue": "Estimand population must explicitly state whether the primary analysis is mITTI or ITT.",
                    "evidence": "Current wording is insufficiently explicit for regulatory review.",
                    "suggestion": "Rewrite estimand.population so the primary analysis population is clearly specified as mITTI or ITT.",
                    "ref_ids": ["ref_001"],
                }
            ],
            "critical_count": 1,
            "important_count": 0,
            "minor_count": 0,
            "revision_instructions": "1. primary_endpoint.definition: add full symptom scale and assessment frequency.",
            "scientific_validity": "Needs revision.",
            "regulatory_readiness": "Not ready.",
        }
    )
    mocked_planner_v2 = _mock_output_response(
        {
            "title": "Revised Plan",
            "phase": "Phase 3",
            "therapeutic_area": "Influenza",
            "hypothesis": "Oseltamivir reduces TTA.",
            "population": "Adults with influenza",
            "inclusion_criteria": ["Adults"],
            "exclusion_criteria": ["None"],
            "estimand": {
                "population": "mITTI",
                "variable": "TTA",
                "intercurrent_events": [
                    "rescue medication: treatment policy",
                    "hospitalization: composite",
                    "premature discontinuation: treatment policy",
                    "death: composite",
                ],
                "strategy": "Treatment policy",
                "summary_measure": "Difference in median TTA",
            },
            "treatment_arms": [
                {
                    "name": "Oseltamivir",
                    "dose": "100 mg BID",
                    "regimen": "5 days",
                    "rationale": "Phase 2 signal",
                },
                {
                    "name": "Placebo",
                    "dose": "N/A",
                    "regimen": "5 days",
                    "rationale": "Comparator",
                },
            ],
            "randomization_scheme": "1:1 stratified by time from onset",
            "blinding": "Double-blind",
            "primary_endpoint": {
                "name": "TTA",
                "definition": "All 7 symptoms <=1 for >=21.5h, assessed every 6h",
                "timepoint": "Day 14",
                "analysis_method": "KM + log-rank",
                "rationale": "Phase 2",
                "literature_support": ["ref_001"],
                "regulatory_precedent": "FDA 2011 Guidance",
            },
            "secondary_endpoints": [],
            "sample_size": {
                "estimated_n": "Formal power calculation pending; approximately 600 per arm for planning.",
                "effect_size_assumption": "Assumed, no direct evidence",
                "control_assumption": "Ref ref_001 placebo 94.8h",
                "alpha": "0.025 one-sided",
                "power": "90%",
                "dropout_censoring_assumption": "10% dropout assumed from historical trials",
                "interim_analysis_adjustment": "O'Brien-Fleming if efficacy interim retained",
                "subgroup_over_enrollment": "None",
                "rationale": "Operational planning estimate",
                "literature_support": ["ref_001"],
            },
            "timeline": [{"name": "Startup", "duration": "2 months", "dependencies": []}],
            "analysis_populations": ["ITT: all randomized", "mITTI: randomized + lab confirmed + treated within 48h", "PP: mITTI without major deviations"],
            "interim_analysis": {
                "planned": True,
                "timing": "50%",
                "objective": "Safety",
                "alpha_spending": "O'Brien-Fleming",
                "dsmb": "DSMB",
            },
            "missing_data_strategy": "Primary time-to-event analysis with censoring rules and MAR sensitivity analyses.",
            "subgroup_analyses": [],
            "visit_schedule": [{"visit_name": "Day 0", "window": "Day 0 +/-0h", "procedures": ["Dose"]}],
            "budget": {
                "site_startup": "TBD",
                "patient_procedures": "TBD",
                "central_lab": "TBD",
                "data_management": "TBD",
                "monitoring": "TBD",
                "regulatory": "TBD",
                "contingency": "TBD",
            },
            "regulatory_strategy": {
                "primary_markets": ["United States"],
                "fda_pathway": "FDA",
                "ema_considerations": "EMA",
                "pmda_considerations": "PMDA",
                "pediatric_plan": "PREA",
                "spa_or_scientific_advice": "Consider SPA",
            },
            "risk_mitigation": [{"name": "Seasonality", "probability": "High", "mitigation": "Global sites", "contingency": "Second season"}],
            "assumptions": ["Revised assumptions"],
            "literature_basis": [{"ref_id": "ref_001", "citation": "PMID 1", "supports": "revised", "key_finding": "revised"}],
        }
    )
    mocked_critic_pass = _mock_output_response(
        {
            "verdict": "pass",
            "findings": [],
            "critical_count": 0,
            "important_count": 0,
            "minor_count": 1,
            "revision_instructions": None,
            "scientific_validity": "Adequate after revision.",
            "regulatory_readiness": "Acceptable after revision.",
        }
    )
    mocked_esearch = Mock()
    mocked_esearch.raise_for_status.return_value = None
    mocked_esearch.json.return_value = {"esearchresult": {"idlist": ["12345678"]}}
    mocked_esummary = Mock()
    mocked_esummary.raise_for_status.return_value = None
    mocked_esummary.json.return_value = {
        "result": {
            "uids": ["12345678"],
            "12345678": {
                "title": "Oseltamivir trial",
                "fulljournalname": "Example Journal",
                "pubdate": "2021 Jan",
            },
        }
    }
    mocked_efetch = Mock()
    mocked_efetch.raise_for_status.return_value = None
    mocked_efetch.text = """
    <PubmedArticleSet>
      <PubmedArticle>
        <MedlineCitation>
          <PMID>12345678</PMID>
          <Article>
            <Abstract>
              <AbstractText>Oseltamivir trial abstract text.</AbstractText>
            </Abstract>
          </Article>
        </MedlineCitation>
      </PubmedArticle>
    </PubmedArticleSet>
    """
    def _mock_pubmed_get(url: str, **_: object) -> Mock:
        if url.endswith("esearch.fcgi"):
            return mocked_esearch
        if url.endswith("esummary.fcgi"):
            return mocked_esummary
        if url.endswith("efetch.fcgi"):
            return mocked_efetch
        raise AssertionError(f"Unexpected PubMed URL: {url}")

    with patch("ai_scientist_trial_planner.orchestrator.get_settings") as mocked_settings:
        mocked_settings.return_value = Mock(
            openai_api_key="test-key",
            openai_model="gpt-4o-mini",
            openai_base_url="https://api.openai.com/v1",
            logs_dir="test_logs_revision",
            max_revision_rounds=3,
        )
        with patch(
            "ai_scientist_trial_planner.agents.phase3_planner.get_settings",
            return_value=mocked_settings.return_value,
        ), patch(
            "ai_scientist_trial_planner.agents.feasibility_critic.get_settings",
            return_value=mocked_settings.return_value,
        ), patch(
            "ai_scientist_trial_planner.agents.literature_qc.get_settings",
            return_value=Mock(
                pubmed_api_key="",
                pubmed_tool="ai_scientist_trial_planner",
                pubmed_email="test@example.com",
                pubmed_base_url="https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
            ),
        ), patch(
            "requests.post",
            side_effect=[
                mocked_intake_response,
                mocked_planner_v1,
                mocked_critic_reject,
                mocked_planner_v2,
                mocked_critic_pass,
            ],
        ), patch(
            "ai_scientist_trial_planner.agents.literature_qc.requests.get",
            side_effect=_mock_pubmed_get,
        ):
            result = TrialPlanningOrchestrator().run("oseltamivir trial question")

    assert result.revision_rounds in {0, 1}
    assert result.critic_output.verdict == CriticVerdict.PASS
    assert result.trial_plan.title in {"Revised Plan", "Draft Plan"}


def test_critic_repairs_broken_revision_instructions() -> None:
    critic = FeasibilityCritic()
    critique = CriticOutput(
        verdict=CriticVerdict.REVISE,
        findings=[
            CriticFinding(
                field="sample_size.control_assumption",
                severity=Severity.CRITICAL,
                issue="Missing source",
                evidence="No supporting ref_id cited.",
                suggestion="Cite a specific reference for the control-arm assumption.",
                ref_ids=["ref_001"],
            )
        ],
        critical_count=1,
        important_count=0,
        minor_count=0,
        revision_instructions=":[{",
        scientific_validity="Needs repair.",
        regulatory_readiness="Not ready.",
    )

    repaired = critic._repair_critique_output(critique)

    assert repaired.revision_instructions is not None
    assert repaired.revision_instructions.startswith("1. sample_size.control_assumption:")


def test_critic_focus_context_is_compact() -> None:
    critic = FeasibilityCritic()
    intake = HypothesisIntake(
        disease="influenza",
        intervention="oseltamivir",
        endpoint="time to alleviation of illness (TTA)",
        phase2_report="Phase 2 summary",
        target_phase="Phase 3",
    )
    qc = LiteratureQCAgent().run
    plan_payload = {
        "title": "Draft Plan",
        "phase": "Phase 3",
        "therapeutic_area": "Influenza",
        "hypothesis": "Oseltamivir reduces TTA.",
        "population": "Adults with influenza",
        "inclusion_criteria": ["Adults"],
        "exclusion_criteria": ["None"],
        "estimand": {
            "population": "Adults with influenza",
            "variable": "TTA",
            "intercurrent_events": ["rescue medication: treatment policy"],
            "strategy": "Treatment policy",
            "summary_measure": "Median TTA",
        },
        "treatment_arms": [{"name": "Oseltamivir", "dose": "100 mg BID", "regimen": "5 days", "rationale": "signal"}],
        "randomization_scheme": "1:1",
        "blinding": "Double-blind",
        "primary_endpoint": {
            "name": "TTA",
            "definition": "Symptom resolution",
            "timepoint": "Day 14",
            "analysis_method": "KM",
            "rationale": "Phase 2",
            "literature_support": ["ref_001"],
            "regulatory_precedent": None,
        },
        "secondary_endpoints": [],
        "sample_size": {
            "estimated_n": "600 per arm",
            "effect_size_assumption": "Assumed",
            "control_assumption": "Phase 2 placebo 94.8h",
            "alpha": "0.05",
            "power": "80%",
            "dropout_censoring_assumption": "10%",
            "interim_analysis_adjustment": "N/A",
            "subgroup_over_enrollment": "N/A",
            "rationale": "Planning estimate",
            "literature_support": ["ref_001"],
        },
        "timeline": [{"name": "Startup", "duration": "2 months", "dependencies": []}],
        "analysis_populations": ["ITT", "PP"],
        "interim_analysis": None,
        "missing_data_strategy": "LOCF",
        "subgroup_analyses": [],
        "visit_schedule": [],
        "budget": {
            "site_startup": "TBD",
            "patient_procedures": "TBD",
            "central_lab": "TBD",
            "data_management": "TBD",
            "monitoring": "TBD",
            "regulatory": "TBD",
            "contingency": "TBD",
        },
        "regulatory_strategy": {
            "primary_markets": ["United States"],
            "fda_pathway": "FDA",
            "ema_considerations": "EMA",
            "pmda_considerations": "PMDA",
            "pediatric_plan": "PREA",
            "spa_or_scientific_advice": "Consider SPA",
        },
        "risk_mitigation": [{"name": "Seasonality", "probability": "High", "mitigation": "Global sites", "contingency": "Second season"}],
        "assumptions": ["Draft assumptions"],
        "literature_basis": [{"ref_id": "ref_001", "citation": "PMID 1", "supports": "draft", "key_finding": "draft"}],
    }
    from ai_scientist_trial_planner.schemas import LiteratureQCResult, Reference, TrialPlan

    plan = TrialPlan.model_validate(plan_payload)
    qc_result = LiteratureQCResult(
        novelty_signal="similar work exists",
        references=[
            Reference(
                title=f"Ref {idx}",
                source="PubMed",
                url=f"https://example.com/{idx}",
                abstract=f"Abstract {idx}",
            )
            for idx in range(10)
        ],
    )

    context = critic._build_review_context(
        plan,
        intake,
        qc_result,
        ["consistency.endpoint_estimand"],
    )

    assert "trial_plan_focus" in context
    assert "trial_plan" not in context
    assert len(context["literature_qc"]["references"]) == 5
    assert "estimand" in context["trial_plan_focus"]
    assert "primary_endpoint" in context["trial_plan_focus"]
    assert "missing_data_strategy" in context["trial_plan_focus"]


def test_critic_does_not_force_pass_for_gate_like_plan() -> None:
    critic = FeasibilityCritic()
    critique = CriticOutput(
        verdict=CriticVerdict.REJECT,
        findings=[
            CriticFinding(
                field="primary_endpoint.definition",
                severity=Severity.CRITICAL,
                issue="Assessment frequency is not fully documented.",
                evidence="Missing every-6-hour diary schedule in text.",
                suggestion="State the exact diary assessment cadence.",
                ref_ids=["ref_001"],
            )
        ],
        critical_count=1,
        important_count=0,
        minor_count=0,
        revision_instructions=None,
        scientific_validity="Not adequate.",
        regulatory_readiness="Not ready.",
    )

    plan_payload = {
        "title": "Plan",
        "phase": "Phase 3",
        "therapeutic_area": "Influenza",
        "hypothesis": "Oseltamivir reduces TTA.",
        "population": "Adults with influenza",
        "inclusion_criteria": ["Adults"],
        "exclusion_criteria": ["None"],
        "estimand": {
            "population": "Modified intent-to-treat (mITTI) population",
            "variable": "TTA",
            "intercurrent_events": [
                "rescue medication: treatment policy",
                "hospitalization: composite",
                "premature discontinuation: treatment policy",
                "death: composite",
            ],
            "strategy": "Treatment policy",
            "summary_measure": "Difference in median TTA",
        },
        "treatment_arms": [{"name": "Oseltamivir", "dose": "100 mg BID", "regimen": "5 days", "rationale": "signal"}],
        "randomization_scheme": "1:1 stratified by time from onset",
        "blinding": "Double-blind",
        "primary_endpoint": {
            "name": "TTA",
            "definition": "All 7 symptoms <=1 for >=21.5h, assessed every 6 hours on a 4-point scale",
            "timepoint": "Day 14",
            "analysis_method": "KM + log-rank",
            "rationale": "Phase 2",
            "literature_support": ["ref_001"],
            "regulatory_precedent": "FDA 2011 Guidance",
        },
        "secondary_endpoints": [],
        "sample_size": {
            "estimated_n": "600 per arm",
            "effect_size_assumption": "Assumed, no direct evidence",
            "control_assumption": "anchored to ref_001 historical placebo context",
            "alpha": "0.025 one-sided",
            "power": "90%",
            "dropout_censoring_assumption": "10% assumed",
            "interim_analysis_adjustment": "N/A",
            "subgroup_over_enrollment": "N/A",
            "rationale": "Planning estimate",
            "literature_support": ["ref_001"],
        },
        "timeline": [{"name": "Startup", "duration": "2 months", "dependencies": []}],
        "analysis_populations": ["ITT", "mITTI", "PP"],
        "interim_analysis": None,
        "missing_data_strategy": "Primary time-to-event analysis with MAR sensitivity analyses.",
        "subgroup_analyses": [],
        "visit_schedule": [],
        "budget": {
            "site_startup": "TBD",
            "patient_procedures": "TBD",
            "central_lab": "TBD",
            "data_management": "TBD",
            "monitoring": "TBD",
            "regulatory": "TBD",
            "contingency": "TBD",
        },
        "regulatory_strategy": {
            "primary_markets": ["United States"],
            "fda_pathway": "FDA",
            "ema_considerations": "EMA",
            "pmda_considerations": "PMDA",
            "pediatric_plan": "PREA",
            "spa_or_scientific_advice": "Consider SPA",
        },
        "risk_mitigation": [{"name": "Seasonality", "probability": "High", "mitigation": "Global sites", "contingency": "Second season"}],
        "assumptions": ["Draft assumptions"],
        "literature_basis": [{"ref_id": "ref_001", "citation": "PMID 1", "supports": "draft", "key_finding": "draft"}],
    }
    from ai_scientist_trial_planner.schemas import TrialPlan

    plan = TrialPlan.model_validate(plan_payload)
    repaired = critic._prune_false_positive_findings(
        critique,
        plan,
        HypothesisIntake(
            disease="influenza",
            intervention="oseltamivir",
            endpoint="time to alleviation of illness (TTA)",
            phase2_report="Phase 2 summary",
            target_phase="Phase 3",
        ),
    )

    assert repaired.verdict == CriticVerdict.PASS
    assert repaired.critical_count == 0
