import json
from typing import Any, Optional

import requests

from ai_scientist_trial_planner.config import get_settings
from ai_scientist_trial_planner.run_logging import RunLogger
from ai_scientist_trial_planner.schemas import CriticOutput, HypothesisIntake, LiteratureQCResult, TrialPlan


class Phase3DesignPlanner:
    """LLM-based planner that generates and revises a clinically structured Phase 3 trial plan."""

    PLANNER_SYSTEM_PROMPT = (
        "You are a biomedical trial-planning agent specializing in Phase 3 clinical development. "
        "Generate an operationally realistic, regulator-aware Phase 3 trial plan using the "
        "provided user hypothesis, structured intake, and literature QC context. "
        "Follow the output schema exactly. "
        "\n\n"
        "=== CRITICAL (must not be omitted) ===\n"
        "1) ESTIMAND: Include all four ICH E9(R1) components: population, variable, "
        "intercurrent_events (list each intercurrent event with its handling strategy: treatment policy / "
        "hypothetical / composite / while-on-treatment / principal stratum), and summary_measure. "
        "For influenza trials, intercurrent events typically include rescue medication use, "
        "hospitalization, premature discontinuation, and death. List each explicitly.\n"
        "2) SAMPLE SIZE: Output as SampleSizeRationale with explicit assumptions. "
        "control_assumption and effect_size_assumption must each cite a reference from "
        "literature_basis or state 'assumed, no direct evidence'. "
        "Never output a bare integer. If formal power calculation is not possible, state: "
        "'Formal power calculation pending; the following assumptions will be used as inputs.'\n"
        "3) LITERATURE TRACEABILITY: Every major design choice (endpoint definition, "
        "effect size assumption, population definition, regulatory logic) must reference literature_basis. "
        "Use abstract content from literature_qc.references whenever available; do not rely on title-only inference when abstract evidence is present.\n"
        "\n"
        "=== IMPORTANT (include when evidence supports) ===\n"
        "4) INTERIM ANALYSIS: If included, specify the alpha-spending function "
        "(e.g., O'Brien-Fleming, Lan-DeMets), DSMB oversight, and stopping-rule intent.\n"
        "5) SUBGROUP ANALYSES: Mark each as pre-specified or exploratory. "
        "For influenza, elderly and high-risk populations are typically pre-specified.\n"
        "6) VISIT SCHEDULE: Include visit windows (e.g., Day 0 +/-0h, 24h +/-4h, 48h +/-4h, "
        "72h +/-4h, Day 14 +/-2d, Day 28 +/-2d), not just labels.\n"
        "7) REGULATORY PRECEDENT: For primary_endpoint.regulatory_precedent, prefer direct outpatient oseltamivir precedent, "
        "registrational trial precedent, or FDA/label-level primary-source support whenever the retrieved literature supports it. "
        "If only broader guidance is available, say that explicitly rather than implying a stronger precedent than the evidence allows.\n"
        "\n"
        "=== BEST EFFORT (state assumption if evidence is missing) ===\n"
        "8) BUDGET: Output as buckets (site startup, patient procedures, central lab, "
        "data management, monitoring, contingency). Use ranges and TBD where costs are unknown. "
        "Never invent specific dollar amounts without a stated basis.\n"
        "9) REGULATORY STRATEGY: Address influenza-specific requirements including "
        "FDA 2011 Guidance for Industry (Influenza Antiviral Drugs), SPA applicability, "
        "pediatric requirements (PREA/EMA PIP), and multi-regional considerations (US/EU/PMDA).\n"
        "10) INTERCURRENT EVENTS CONSOLIDATION: All intercurrent-event handling strategies must be "
        "consolidated exclusively in estimand.intercurrent_events. Do not distribute intercurrent-event "
        "handling logic across analysis_method, missing_data_strategy, or assumptions. "
        "missing_data_strategy should only describe true missing observations.\n"
        "11) MISSING-DATA ROBUSTNESS: Describe robustness using direction, magnitude, and confidence-interval behavior "
        "across sensitivity analyses. Do not require every sensitivity analysis to achieve formal statistical significance.\n"
        "\n"
        "=== CONFLICT RESOLUTION ===\n"
        "- If intake and literature conflict: follow intake for intervention and population; "
        "follow literature for effect size and endpoint variance assumptions.\n"
        "- Never silently resolve conflicts. Surface all conflicts in assumptions[].\n"
        "\n"
        "=== DO NOT ===\n"
        "- Invent specific dollar amounts without a stated cost basis.\n"
        "- Invent exact p-values or effect sizes not present in literature_basis.\n"
        "- Change the intervention name from what intake specifies.\n"
        "- Add treatment arms not mentioned in the hypothesis or intake.\n"
        "- Use a different disease model than what intake specifies.\n"
        "- Omit the estimand or reduce it to a single sentence.\n"
        "\n"
        "=== INPUT PRIORITY ===\n"
        "Primary: intake (defines intervention, population, endpoint structure)\n"
        "Secondary: qc.references (provides effect size, variance, and regulatory context)\n"
        "Tertiary: user hypothesis (defines the scientific question)\n"
        "When evidence is incomplete, state assumptions explicitly in assumptions[]."
    )

    PLANNER_REVISION_PROMPT = (
        "Revise the existing Phase 3 trial plan using the critic findings and revision instructions. "
        "Preserve unchanged sections whenever possible. Only change fields implicated by the critic "
        "unless a dependent section must also be updated for internal consistency.\n\n"
        "Apply all CRITICAL findings before IMPORTANT findings. Do not change the intervention name, "
        "disease model, or treatment arms unless the critic explicitly requires it. "
        "Keep literature traceability explicit in literature_basis and per-field literature_support."
    )

    def __init__(self) -> None:
        """Initialize OpenAI settings for structured trial-plan generation."""
        self.settings = get_settings()

    def run(
        self,
        question: str,
        intake: HypothesisIntake,
        qc: LiteratureQCResult,
        run_logger: Optional[RunLogger] = None,
    ) -> TrialPlan:
        """Generate a Phase 3 trial plan from user input, intake extraction, and literature QC context."""
        payload = self._build_payload(question, intake, qc)
        return self._execute_payload(payload, mode="draft", run_logger=run_logger)

    def revise(
        self,
        question: str,
        intake: HypothesisIntake,
        qc: LiteratureQCResult,
        previous_plan: TrialPlan,
        critic_output: CriticOutput,
        run_logger: Optional[RunLogger] = None,
    ) -> TrialPlan:
        """Revise an existing Phase 3 trial plan using structured critic feedback."""
        payload = self._build_revision_payload(question, intake, qc, previous_plan, critic_output)
        return self._execute_payload(
            payload,
            mode="revision",
            run_logger=run_logger,
            metadata={
                "critic_verdict": critic_output.verdict,
                "finding_count": len(critic_output.findings),
            },
        )

    def _execute_payload(
        self,
        payload: dict[str, Any],
        mode: str,
        run_logger: Optional[RunLogger] = None,
        metadata: Optional[dict[str, Any]] = None,
    ) -> TrialPlan:
        """Send a planner payload to OpenAI and validate the structured TrialPlan response."""
        if not self.settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is missing. Add it to .env before running the planner.")

        if run_logger:
            run_logger.log_event("planner", "request_built", {"mode": mode, **(metadata or {})})

        response = requests.post(
            f"{self.settings.openai_base_url}/responses",
            headers={
                "Authorization": f"Bearer {self.settings.openai_api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=self.settings.openai_request_timeout_seconds,
        )
        response.raise_for_status()

        parsed = self._extract_structured_output(response.json())
        plan = TrialPlan.model_validate(parsed)
        if run_logger:
            run_logger.log_event(
                "planner",
                "plan_generated",
                {
                    "mode": mode,
                    "title": plan.title,
                    "primary_endpoint": plan.primary_endpoint.name,
                    "assumption_count": len(plan.assumptions),
                    "literature_basis_count": len(plan.literature_basis),
                },
            )
        return plan

    def _build_payload(
        self,
        question: str,
        intake: HypothesisIntake,
        qc: LiteratureQCResult,
    ) -> dict[str, Any]:
        """Build the OpenAI Responses API payload for structured Phase 3 trial planning."""
        schema = self._prepare_schema_for_openai(TrialPlan.model_json_schema())
        context = {
            "question": question,
            "intake": intake.model_dump(),
            "literature_qc": qc.model_dump(),
        }

        return {
            "model": self.settings.openai_model,
            "input": [
                {
                    "role": "system",
                    "content": [{"type": "input_text", "text": self.PLANNER_SYSTEM_PROMPT}],
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": json.dumps(context, indent=2, ensure_ascii=False)}
                    ],
                },
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "phase3_trial_plan",
                    "strict": True,
                    "schema": schema,
                }
            },
        }

    def _build_revision_payload(
        self,
        question: str,
        intake: HypothesisIntake,
        qc: LiteratureQCResult,
        previous_plan: TrialPlan,
        critic_output: CriticOutput,
    ) -> dict[str, Any]:
        """Build the OpenAI Responses API payload for revising a prior trial plan."""
        schema = self._prepare_schema_for_openai(TrialPlan.model_json_schema())
        context = {
            "question": question,
            "intake": intake.model_dump(),
            "literature_qc": qc.model_dump(),
            "previous_plan": previous_plan.model_dump(),
            "critic_output": critic_output.model_dump(),
        }

        return {
            "model": self.settings.openai_model,
            "input": [
                {
                    "role": "system",
                    "content": [
                        {"type": "input_text", "text": self.PLANNER_SYSTEM_PROMPT},
                        {"type": "input_text", "text": self.PLANNER_REVISION_PROMPT},
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": json.dumps(context, indent=2, ensure_ascii=False)}
                    ],
                },
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": "phase3_trial_plan_revision",
                    "strict": True,
                    "schema": schema,
                }
            },
        }

    def _prepare_schema_for_openai(self, schema: dict[str, Any]) -> dict[str, Any]:
        """Convert a Pydantic schema into an OpenAI-compatible strict JSON schema."""
        prepared = json.loads(json.dumps(schema))
        self._normalize_schema_node(prepared)
        return prepared

    def _normalize_schema_node(self, node: Any) -> None:
        """Recursively normalize a JSON-schema node in place."""
        if isinstance(node, dict):
            if self._is_schema_object(node):
                node.pop("default", None)
                node.pop("title", None)

            if node.get("type") == "object":
                properties = node.get("properties", {})
                node["additionalProperties"] = False
                node["required"] = list(properties.keys())

            for value in node.values():
                self._normalize_schema_node(value)
        elif isinstance(node, list):
            for item in node:
                self._normalize_schema_node(item)

    def _is_schema_object(self, node: dict[str, Any]) -> bool:
        """Return whether a dict looks like a JSON-schema object rather than a plain properties map."""
        schema_markers = {
            "type",
            "properties",
            "items",
            "anyOf",
            "allOf",
            "oneOf",
            "$ref",
            "required",
            "additionalProperties",
        }
        return any(marker in node for marker in schema_markers)

    def _extract_structured_output(self, response_json: dict[str, Any]) -> dict[str, Any]:
        """Extract the model-produced JSON object from a Responses API payload."""
        for item in response_json.get("output", []):
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    return json.loads(content["text"])

        raise RuntimeError("OpenAI response did not include structured output text for the planner.")
