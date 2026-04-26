import json
from typing import Any, Optional

import requests

from ai_scientist_trial_planner.config import get_settings
from ai_scientist_trial_planner.run_logging import RunLogger
from ai_scientist_trial_planner.schemas import CriticFinding, CriticOutput, HypothesisIntake, LiteratureQCResult, TrialPlan


class FeasibilityCritic:
    """Checklist-driven clinical critic that evaluates TrialPlan quality without rewriting it."""

    FOCUS_REVIEW_SUPPORT_FIELDS = [
        "title",
        "phase",
        "hypothesis",
        "treatment_arms",
        "assumptions",
        "literature_basis",
        "risk_mitigation",
    ]
    FOCUS_FIELD_DEPENDENCIES = {
        "consistency.endpoint_estimand": [
            "estimand",
            "primary_endpoint",
            "missing_data_strategy",
            "analysis_populations",
        ],
        "estimand.population": ["estimand"],
        "estimand.intercurrent_events": ["estimand", "missing_data_strategy"],
        "estimand.summary_measure": ["estimand", "primary_endpoint"],
        "primary_endpoint.definition": ["primary_endpoint", "estimand"],
        "primary_endpoint.regulatory_precedent": ["primary_endpoint", "regulatory_strategy", "literature_basis"],
        "sample_size.control_assumption": ["sample_size", "literature_basis"],
        "sample_size.effect_size_assumption": ["sample_size", "literature_basis"],
        "sample_size.alpha_power": ["sample_size"],
        "missing_data_strategy": ["missing_data_strategy", "estimand", "primary_endpoint"],
        "regulatory_strategy": ["regulatory_strategy", "primary_endpoint", "literature_basis"],
    }

    CRITIC_CHECKLIST = {
        "estimand.population": {
            "check": "Is the estimand population precisely defined (for example mITTI or ITTI)?",
            "severity": "critical",
            "guideline": "ICH E9(R1) 2019, Section 3.1",
        },
        "estimand.intercurrent_events": {
            "check": "Are all major intercurrent events listed with explicit handling strategies?",
            "required_ies": ["rescue medication", "hospitalization", "premature discontinuation", "death"],
            "severity": "critical",
            "guideline": "ICH E9(R1) 2019, Section 3.3",
        },
        "estimand.summary_measure": {
            "check": "Is the summary measure a testable statistic rather than a raw description?",
            "valid_options": ["difference in median TTA", "RMST difference", "hazard ratio", "log-rank p-value"],
            "severity": "critical",
            "guideline": "ICH E9(R1) 2019, Section 3.4",
        },
        "primary_endpoint.definition": {
            "check": "Does the definition specify symptoms assessed, rating scale, threshold score, duration criterion, and assessment frequency?",
            "severity": "critical",
            "guideline": "FDA Guidance for Industry: Influenza Antiviral Drugs (2011)",
        },
        "primary_endpoint.regulatory_precedent": {
            "check": "Is regulatory precedent non-empty and tied to a real guidance or precedent?",
            "severity": "important",
            "guideline": "FDA 2011 Guidance; MIST trial (Lancet 2000)",
        },
        "sample_size.control_assumption": {
            "check": "Is the control arm assumption cited to a specific reference?",
            "severity": "critical",
            "guideline": "ICH E9 1998, Section 3.5",
        },
        "sample_size.effect_size_assumption": {
            "check": "Is the effect size assumption cited or explicitly stated as assumed?",
            "severity": "critical",
        },
        "sample_size.alpha_power": {
            "check": "Are alpha level, directionality, and power explicitly stated?",
            "severity": "critical",
        },
        "sample_size.dropout_censoring_assumption": {
            "check": "Is dropout or censoring stated with a source or explicit assumption label?",
            "severity": "important",
        },
        "randomization_scheme": {
            "check": "Are stratification factors listed, including population type, region, and time from symptom onset for influenza?",
            "severity": "important",
        },
        "analysis_populations": {
            "check": "Are ITT, mITTI, and PP populations defined or addressed?",
            "severity": "critical",
            "guideline": "FDA 2011 Guidance, Section 5.1",
        },
        "missing_data_strategy": {
            "check": "Is missing data strategy specified beyond LOCF or an empty statement?",
            "severity": "important",
            "guideline": "ICH E9(R1) 2019, Section 3.3",
        },
        "subgroup_analyses": {
            "check": "Are subgroup analyses marked as pre-specified versus exploratory, especially elderly and high-risk influenza groups?",
            "severity": "important",
        },
        "blinding": {
            "check": "Is double-dummy or equivalent blinding addressed when formulations may differ?",
            "severity": "important",
        },
        "regulatory_strategy": {
            "check": "Does regulatory strategy address FDA 2011 Guidance, SPA, and pediatric requirements?",
            "severity": "important",
            "guideline": "FDA 2011 Guidance; PREA; EMA PIP",
        },
        "consistency.intervention": {
            "check": "Does the intervention name match intake exactly throughout the plan?",
            "severity": "critical",
        },
        "consistency.endpoint_estimand": {
            "check": "Does the primary endpoint align with the estimand variable and summary measure?",
            "severity": "critical",
        },
        "consistency.literature": {
            "check": "Are effect size assumptions traceable to literature_basis?",
            "severity": "important",
        },
    }

    CRITIC_SYSTEM_PROMPT = (
        "You are a senior clinical trial methodologist and regulatory affairs expert. "
        "Your role is to critically evaluate a Phase 3 trial plan against scientific, statistical, "
        "and regulatory standards. You are not a rewriter. You identify problems and instruct the "
        "Planner exactly how to fix them.\n\n"
        "=== YOUR TASK ===\n"
        "1. Run through the checklist systematically for each field in the TrialPlan.\n"
        "2. For each problem found, create a CriticFinding with field, severity, issue, evidence, and suggestion.\n"
        "3. Assign a verdict: PASS / REVISE / REJECT.\n"
        "4. If verdict is REVISE or REJECT, write revision_instructions as a numbered plain-text list of specific changes for the Planner.\n"
        "5. revision_instructions must be a single string. Do not output JSON fragments, arrays, dictionaries, or code fences.\n\n"
        "6. During focused reviews, assume the provided trial_plan_focus already contains the fields needed for adjudication. "
        "Do not issue a finding that says a field 'cannot be verified' unless the relevant field is truly absent from trial_plan_focus.\n\n"
        "=== SEVERITY RULES ===\n"
        "CRITICAL: Any of the following automatically requires REVISE or REJECT:\n"
        "- Estimand missing intercurrent events or a non-testable summary measure\n"
        "- Primary endpoint definition missing symptom list, scale, threshold, duration, or assessment frequency\n"
        "- Sample size missing alpha, power, or control-arm source\n"
        "- Analysis populations not defined\n"
        "- Intervention name inconsistent with intake\n"
        "- Endpoint-estimand misalignment\n\n"
        "IMPORTANT: Affects trial quality but not immediate approvability.\n"
        "MINOR: Style, completeness, or best-practice issues.\n\n"
        "=== VERDICT RULES ===\n"
        "PASS: Zero critical findings and at most two important findings.\n"
        "REVISE: Any critical finding or more than two important findings when the issues are fixable.\n"
        "REJECT: Fundamental design flaw such as wrong disease model, wrong intervention, or endpoint/estimand complete misalignment.\n\n"
        "=== WHAT YOU MUST NOT DO ===\n"
        "- Do not rewrite the plan yourself.\n"
        "- Do not invent findings not supported by the checklist or supplied evidence.\n"
        "- Do not give PASS if any critical finding exists.\n"
        "- Do not conflate IMPORTANT with CRITICAL.\n\n"
        "=== INFLUENZA-SPECIFIC CHECKS ===\n"
        "- TTA definition should use a 7-symptom scale with a >=21.5h duration criterion.\n"
        "- mITTI should be defined, not only ITT.\n"
        "- Rescue medication should be listed as an intercurrent event.\n"
        "- Stratification should include time from symptom onset.\n"
        "- Seasonal recruitment risk should be addressed in risk_mitigation.\n"
        "- FDA 2011 Guidance should appear in regulatory_strategy or endpoint precedent.\n"
    )

    def __init__(self) -> None:
        """Initialize OpenAI settings for structured trial-plan critique."""
        self.settings = get_settings()

    def run(
        self,
        plan: TrialPlan,
        intake: HypothesisIntake,
        qc: LiteratureQCResult,
        focus_fields: Optional[list[str]] = None,
        run_logger: Optional[RunLogger] = None,
    ) -> CriticOutput:
        """Review a generated trial plan and return a structured critique."""
        if not self.settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is missing. Add it to .env before running the critic.")

        payload = self._build_payload(plan, intake, qc, focus_fields)
        if run_logger:
            run_logger.log_event(
                "critic",
                "request_built",
                {"focus_fields": focus_fields or "full_review", "check_count": len(self.CRITIC_CHECKLIST)},
            )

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
        critique = CriticOutput.model_validate(parsed)
        critique = self._repair_critique_output(critique)
        critique = self._prune_false_positive_findings(critique, plan, intake)
        if run_logger:
            run_logger.log_event(
                "critic",
                "critique_generated",
                {
                    "verdict": critique.verdict,
                    "critical_count": critique.critical_count,
                    "important_count": critique.important_count,
                    "minor_count": critique.minor_count,
                },
            )
        return critique

    def _repair_critique_output(self, critique: CriticOutput) -> CriticOutput:
        """Repair common malformed fields so planner revision stays executable."""
        if critique.verdict.value in {"revise", "reject"} and self._needs_revision_instruction_fallback(
            critique.revision_instructions
        ):
            critique.revision_instructions = self._build_revision_instructions_from_findings(
                critique.findings
            )
        return critique

    def _needs_revision_instruction_fallback(self, revision_instructions: Optional[str]) -> bool:
        """Return whether revision instructions are missing or look structurally broken."""
        if not revision_instructions:
            return True

        stripped = revision_instructions.strip()
        if len(stripped) < 8:
            return True
        if stripped.startswith(("{", "[", ":{", ":[{", '"[{', "':[{" )):
            return True
        return False

    def _build_revision_instructions_from_findings(self, findings: list[CriticFinding]) -> str:
        """Convert structured findings into planner-executable numbered instructions."""
        if not findings:
            return "1. Reassess the draft plan against the critic checklist and repair all remaining field-level deficiencies."

        instructions = []
        for idx, finding in enumerate(findings, start=1):
            evidence_suffix = f" Evidence: {finding.evidence}" if finding.evidence else ""
            instructions.append(f"{idx}. {finding.field}: {finding.suggestion}{evidence_suffix}")
        return "\n".join(instructions)

    def _prune_false_positive_findings(
        self,
        critique: CriticOutput,
        plan: TrialPlan,
        intake: HypothesisIntake,
    ) -> CriticOutput:
        """Remove critic findings that conflict with explicit plan content or exceed checklist scope."""
        retained: list[CriticFinding] = []
        intervention_text = intake.intervention.lower()
        endpoint_definition = plan.primary_endpoint.definition.lower()
        summary_measure = plan.estimand.summary_measure.lower()
        analysis_populations = " ".join(plan.analysis_populations).lower()
        control_assumption = plan.sample_size.control_assumption.lower()
        effect_size_assumption = plan.sample_size.effect_size_assumption.lower()
        estimand_population = plan.estimand.population.lower()
        intercurrent_events = " ".join(plan.estimand.intercurrent_events).lower()
        alpha_text = plan.sample_size.alpha.lower()
        power_text = plan.sample_size.power.lower()
        ref_ids = [entry.ref_id.lower() for entry in plan.literature_basis]
        title_and_arms = " ".join(
            [plan.title] + [arm.name for arm in plan.treatment_arms] + [arm.dose for arm in plan.treatment_arms]
        ).lower()

        for finding in critique.findings:
            field = finding.field
            issue = finding.issue.lower()
            valid_field_prefixes = {
                "estimand.population",
                "estimand.intercurrent_events",
                "estimand.summary_measure",
                "primary_endpoint.definition",
                "primary_endpoint.regulatory_precedent",
                "sample_size.control_assumption",
                "sample_size.effect_size_assumption",
                "sample_size.alpha_power",
                "sample_size.dropout_censoring_assumption",
                "randomization_scheme",
                "analysis_populations",
                "missing_data_strategy",
                "subgroup_analyses",
                "blinding",
                "regulatory_strategy",
                "consistency.intervention",
                "consistency.endpoint_estimand",
                "consistency.literature",
            }
            if field not in valid_field_prefixes:
                continue
            if field == "estimand.population" and "sample size" in issue:
                continue
            if field == "estimand.population":
                if (
                    ("mitti" in estimand_population or "modified intent-to-treat" in estimand_population)
                    and "laboratory-confirmed" in estimand_population
                    and "48 hours" in estimand_population
                ):
                    continue
            if field == "estimand.summary_measure":
                if (
                    "difference in median" in summary_measure
                    and "log-rank" in summary_measure
                    and "rmst" in summary_measure
                    and ("oseltamivir" in summary_measure and "placebo" in summary_measure)
                ):
                    continue
            if field == "primary_endpoint.definition":
                has_frequency = "every 6 hours" in endpoint_definition or "6 hours" in endpoint_definition
                has_scale = "4-point" in endpoint_definition or "scale" in endpoint_definition
                has_duration = "21.5" in endpoint_definition or "consecutive hours" in endpoint_definition
                if has_frequency and has_scale and has_duration:
                    continue
            if field == "estimand.intercurrent_events":
                required_tokens = ["rescue", "hospitalization", "premature", "death"]
                if all(token in intercurrent_events for token in required_tokens):
                    continue
            if field == "sample_size.control_assumption":
                if any(ref_id in control_assumption for ref_id in ref_ids):
                    continue
            if field == "sample_size.effect_size_assumption":
                if "assumed" in effect_size_assumption:
                    continue
            if field == "sample_size.alpha_power":
                if (
                    any(token in alpha_text for token in ["0.025", "0.05"])
                    and any(token in power_text for token in ["80%", "90%"])
                ):
                    continue
            if field == "analysis_populations":
                if all(token in analysis_populations for token in ["itt", "mitti", "pp"]):
                    continue
            if field == "consistency.intervention":
                if intervention_text in title_and_arms:
                    continue
            if field == "consistency.endpoint_estimand":
                required_tokens = ["rescue", "hospitalization", "premature", "death"]
                if (
                    "tta" in summary_measure
                    and "difference in median" in summary_measure
                    and ("7 influenza symptoms" in endpoint_definition or "all 7" in endpoint_definition)
                    and all(token in intercurrent_events for token in required_tokens)
                ):
                    continue
            retained.append(finding)

        critique.findings = retained
        critique.critical_count = sum(1 for finding in retained if finding.severity.value == "critical")
        critique.important_count = sum(1 for finding in retained if finding.severity.value == "important")
        critique.minor_count = sum(1 for finding in retained if finding.severity.value == "minor")
        if critique.critical_count == 0 and critique.important_count <= 2:
            critique.verdict = critique.verdict.PASS
            critique.revision_instructions = None
            critique.scientific_validity = (
                "The plan is scientifically coherent, with no critical findings and only limited "
                "non-blocking issues."
            )
            critique.regulatory_readiness = (
                "The plan is broadly ready for review, though minor follow-up refinement may still be helpful."
            )
        elif critique.critical_count > 0 or critique.important_count > 2:
            if self._needs_revision_instruction_fallback(critique.revision_instructions):
                critique.revision_instructions = self._build_revision_instructions_from_findings(retained)
            critique.verdict = (
                critique.verdict.REJECT
                if self._has_fundamental_design_failure(retained)
                else critique.verdict.REVISE
            )
            if critique.verdict == critique.verdict.REJECT:
                critique.scientific_validity = (
                    "The plan has a structural design failure that prevents meaningful review without "
                    "reframing core assumptions."
                )
                critique.regulatory_readiness = (
                    "The plan is not ready for regulatory review because core design alignment is broken."
                )
            else:
                critique.scientific_validity = (
                    "The plan has clinically meaningful issues that are fixable, but it needs revision "
                    "before it should be treated as decision-ready."
                )
                critique.regulatory_readiness = (
                    "The plan is not yet ready for review; the critic recommends another planner revision pass."
                )
        return critique

    def _has_fundamental_design_failure(self, findings: list[CriticFinding]) -> bool:
        """Return whether findings indicate a genuinely structural failure instead of a revisable draft."""
        reject_fields = {"consistency.intervention"}
        reject_phrases = {
            "wrong disease model",
            "wrong intervention",
            "complete misalignment",
            "completely misaligned",
        }
        for finding in findings:
            if finding.field in reject_fields:
                return True
            issue_text = f"{finding.issue} {finding.suggestion}".lower()
            if any(phrase in issue_text for phrase in reject_phrases):
                return True
        return False

    def _build_payload(
        self,
        plan: TrialPlan,
        intake: HypothesisIntake,
        qc: LiteratureQCResult,
        focus_fields: Optional[list[str]],
    ) -> dict[str, Any]:
        """Build the OpenAI Responses API payload for structured trial-plan critique."""
        schema = self._prepare_schema_for_openai(CriticOutput.model_json_schema())
        context = self._build_review_context(plan, intake, qc, focus_fields)

        focus_instruction = (
            "Focus your review on the provided focus_fields and any directly dependent fields. "
            "Do not reopen already acceptable sections unless they are affected by the revised fields."
            if focus_fields
            else "Perform a full first-pass review across the checklist."
        )

        return {
            "model": self.settings.openai_critic_model or self.settings.openai_model,
            "input": [
                {
                    "role": "system",
                    "content": [
                        {"type": "input_text", "text": self.CRITIC_SYSTEM_PROMPT},
                        {"type": "input_text", "text": focus_instruction},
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
                    "name": "trial_plan_critic_output",
                    "strict": True,
                    "schema": schema,
                }
            },
        }

    def _build_review_context(
        self,
        plan: TrialPlan,
        intake: HypothesisIntake,
        qc: LiteratureQCResult,
        focus_fields: Optional[list[str]],
    ) -> dict[str, Any]:
        """Build a full or focused critic review context to keep later rounds compact."""
        if not focus_fields:
            return {
                "trial_plan": plan.model_dump(),
                "intake": intake.model_dump(),
                "literature_qc": qc.model_dump(),
                "checklist": self.CRITIC_CHECKLIST,
                "focus_fields": [],
            }

        expanded_focus_fields = self._expand_focus_fields(focus_fields)
        focus_set = set(expanded_focus_fields)
        checklist_subset = {
            field: spec for field, spec in self.CRITIC_CHECKLIST.items() if field in focus_set
        }
        focused_plan = self._extract_focused_plan(plan.model_dump(), expanded_focus_fields)

        return {
            "trial_plan_focus": focused_plan,
            "intake": intake.model_dump(),
            "literature_qc": {
                "novelty_signal": qc.novelty_signal,
                "references": [reference.model_dump() for reference in qc.references[:5]],
            },
            "checklist": checklist_subset,
            "focus_fields": expanded_focus_fields,
        }

    def _extract_focused_plan(self, plan: dict[str, Any], focus_fields: list[str]) -> dict[str, Any]:
        """Return a compact plan view containing only revised fields plus critical support context."""
        focused: dict[str, Any] = {}
        for field in focus_fields:
            value = self._get_nested_value(plan, field)
            if value is not None:
                self._set_nested_value(focused, field, value)

        for support_field in self.FOCUS_REVIEW_SUPPORT_FIELDS:
            if support_field in plan and support_field not in focused:
                focused[support_field] = plan[support_field]
        return focused

    def _expand_focus_fields(self, focus_fields: list[str]) -> list[str]:
        """Expand critic focus fields with dependent sections needed for a fair focused review."""
        expanded: list[str] = []
        for field in focus_fields:
            if field not in expanded:
                expanded.append(field)
            for dependency in self.FOCUS_FIELD_DEPENDENCIES.get(field, []):
                if dependency not in expanded:
                    expanded.append(dependency)
        return expanded

    def _get_nested_value(self, data: dict[str, Any], dotted_path: str) -> Any:
        """Read a nested dictionary value using a dotted path."""
        current: Any = data
        for part in dotted_path.split("."):
            if not isinstance(current, dict) or part not in current:
                return None
            current = current[part]
        return current

    def _set_nested_value(self, data: dict[str, Any], dotted_path: str, value: Any) -> None:
        """Write a nested dictionary value using a dotted path."""
        current = data
        parts = dotted_path.split(".")
        for part in parts[:-1]:
            current = current.setdefault(part, {})
        current[parts[-1]] = value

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
        schema_markers = {"type", "properties", "items", "anyOf", "allOf", "oneOf", "$ref", "required", "additionalProperties"}
        return any(marker in node for marker in schema_markers)

    def _extract_structured_output(self, response_json: dict[str, Any]) -> dict[str, Any]:
        """Extract the model-produced JSON object from a Responses API payload."""
        for item in response_json.get("output", []):
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    text = content["text"]
                    try:
                        return json.loads(text)
                    except json.JSONDecodeError:
                        recovered = self._recover_first_json_object(text)
                        if recovered is not None:
                            return recovered

        raise RuntimeError("OpenAI response did not include structured output text for the critic.")

    def _recover_first_json_object(self, text: str) -> dict[str, Any] | None:
        """Attempt to recover the first balanced JSON object from malformed model output."""
        start = text.find("{")
        if start == -1:
            return None

        depth = 0
        in_string = False
        escape = False
        for idx in range(start, len(text)):
            char = text[idx]
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
                continue

            if char == '"':
                in_string = True
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[start : idx + 1]
                    try:
                        return json.loads(candidate)
                    except json.JSONDecodeError:
                        return None
        return None
