import json
import sys
from pathlib import Path
from typing import Any

import streamlit as st

SRC_ROOT = Path(__file__).resolve().parents[2]
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from ai_scientist_trial_planner.orchestrator import TrialPlanningOrchestrator


st.set_page_config(
    page_title="AccelP3 Trial Planner",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def _inject_styles() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 2rem;
            max-width: 1500px;
        }
        .hero {
            padding: 1.35rem 1.4rem;
            border: 1px solid #e6e0d5;
            border-radius: 18px;
            background: linear-gradient(180deg, #fffdfa 0%, #faf7f1 100%);
            margin-bottom: 1rem;
        }
        .hero h1 {
            margin: 0 0 0.35rem 0;
            font-size: 2rem;
            color: #1e293b;
        }
        .hero p {
            margin: 0;
            color: #64748b;
            line-height: 1.6;
        }
        .section-card {
            border: 1px solid #e6e0d5;
            border-radius: 18px;
            background: #fffdfa;
            padding: 1rem 1.05rem;
            margin-bottom: 1rem;
        }
        .section-label {
            color: #2563eb;
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 0.4rem;
        }
        .section-title {
            margin: 0 0 0.25rem 0;
            color: #0f172a;
            font-size: 1.2rem;
            font-weight: 700;
        }
        .section-copy {
            margin: 0 0 0.9rem 0;
            color: #64748b;
            line-height: 1.6;
            font-size: 0.95rem;
        }
        .mini-card {
            border: 1px solid #ece7dd;
            border-radius: 14px;
            background: #fffefb;
            padding: 0.9rem 0.95rem;
            height: 100%;
        }
        .mini-card h4 {
            margin: 0 0 0.4rem 0;
            color: #1e293b;
            font-size: 0.98rem;
        }
        .mini-card p, .mini-card li {
            color: #64748b;
            line-height: 1.55;
            font-size: 0.93rem;
        }
        .metric-strip {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 0.75rem;
            margin-top: 0.8rem;
        }
        .metric-box {
            border: 1px solid #ece7dd;
            border-radius: 14px;
            background: #fffefb;
            padding: 0.8rem 0.9rem;
        }
        .metric-box .label {
            color: #2563eb;
            text-transform: uppercase;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.06em;
        }
        .metric-box .value {
            margin-top: 0.45rem;
            color: #111827;
            font-size: 1.1rem;
            font-weight: 700;
        }
        .query-box {
            border: 1px solid #ece7dd;
            border-radius: 14px;
            background: #fbf8f2;
            padding: 0.75rem 0.85rem;
            margin-bottom: 0.6rem;
        }
        .query-box code {
            white-space: pre-wrap;
            word-break: break-word;
            color: #355b1b;
            font-size: 0.9rem;
        }
        .note-box {
            border: 1px solid #e0e7ff;
            border-radius: 14px;
            background: #f8fbff;
            padding: 0.8rem 0.9rem;
            color: #475569;
            line-height: 1.6;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _load_log_messages(log_path: str) -> list[str]:
    path = Path(log_path)
    if not path.exists():
        return []

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []

    messages: list[str] = []
    for event in payload.get("events", []):
        stage = event.get("stage", "")
        name = event.get("event", "")
        body = event.get("payload", {})
        text = f"{stage}: {name}"
        if body:
            text = f"{text} — {json.dumps(body, ensure_ascii=False)}"
        messages.append(text)
    return messages


def _render_reference(reference: dict[str, Any]) -> None:
    st.markdown(
        f"""
        <div class="mini-card">
          <h4>{reference.get("title", "Untitled reference")}</h4>
          <p><strong>Source:</strong> {reference.get("source", "Unknown source")}</p>
          <p><strong>PMID:</strong> {reference.get("pmid") or "N/A"}</p>
          <p><strong>Matched query:</strong> {reference.get("matched_query") or "N/A"}</p>
          <p><strong>Abstract:</strong> {reference.get("abstract") or "No abstract returned."}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_plan_overview(result: dict[str, Any]) -> None:
    plan = result["trial_plan"]
    timeline = plan["timeline"]
    budget = plan["budget"]
    literature_basis = plan["literature_basis"]

    st.markdown(
        """
        <div class="section-card">
          <div class="section-label">At a Glance</div>
          <div class="section-title">Plan summary</div>
          <div class="section-copy">
            This is the clean executive view: what is being tested, how the study is structured,
            what the timeline looks like, and which evidence anchors the design.
          </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        f"""
        <div class="metric-strip">
          <div class="metric-box"><div class="label">Phase</div><div class="value">{plan['phase']}</div></div>
          <div class="metric-box"><div class="label">Population</div><div class="value">{plan['population']}</div></div>
          <div class="metric-box"><div class="label">References</div><div class="value">{len(result['literature_qc']['references'])}</div></div>
          <div class="metric-box"><div class="label">Revision Rounds</div><div class="value">{result['revision_rounds']}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown('<div class="mini-card">', unsafe_allow_html=True)
        st.markdown("#### Timeline")
        for item in timeline:
            st.write(f"- {item['name']}: {item['duration']}")
        st.markdown("</div>", unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="mini-card">', unsafe_allow_html=True)
        st.markdown("#### Budget Snapshot")
        st.write(f"- Site startup: {budget['site_startup']}")
        st.write(f"- Patient procedures: {budget['patient_procedures']}")
        st.write(f"- Central lab: {budget['central_lab']}")
        st.write(f"- Monitoring: {budget['monitoring']}")
        st.markdown("</div>", unsafe_allow_html=True)

    with st.expander("Literature basis used by the planner", expanded=False):
        for item in literature_basis:
            st.write(f"- {item['ref_id']}: {item['supports']}")

    st.markdown("</div>", unsafe_allow_html=True)


def _render_design_tabs(result: dict[str, Any]) -> None:
    plan = result["trial_plan"]
    tab_overview, tab_stats, tab_ops, tab_internal = st.tabs(
        ["Design Core", "Endpoints & Statistics", "Operations & Regulatory", "Internal Review"]
    )

    with tab_overview:
        col1, col2 = st.columns(2, gap="large")
        with col1:
            st.markdown("### Population")
            st.write(plan["population"])
            st.markdown("### Inclusion Criteria")
            for item in plan["inclusion_criteria"]:
                st.write(f"- {item}")
            st.markdown("### Exclusion Criteria")
            for item in plan["exclusion_criteria"]:
                st.write(f"- {item}")
        with col2:
            st.markdown("### Treatment Arms")
            for arm in plan["treatment_arms"]:
                st.write(f"- {arm['name']} — {arm['dose']} — {arm['regimen']}")
            st.markdown("### Estimand")
            st.write(plan["estimand"]["population"])
            st.write(plan["estimand"]["summary_measure"])
            for item in plan["estimand"]["intercurrent_events"]:
                st.write(f"- {item}")

    with tab_stats:
        st.markdown("### Primary Endpoint")
        st.write(plan["primary_endpoint"]["name"])
        st.write(plan["primary_endpoint"]["definition"])
        st.caption(plan["primary_endpoint"]["analysis_method"])
        st.markdown("### Sample Size Rationale")
        st.write(f"- Estimated N: {plan['sample_size']['estimated_n']}")
        st.write(f"- Control assumption: {plan['sample_size']['control_assumption']}")
        st.write(f"- Effect-size assumption: {plan['sample_size']['effect_size_assumption']}")
        st.write(f"- Alpha: {plan['sample_size']['alpha']}")
        st.write(f"- Power: {plan['sample_size']['power']}")
        st.write(f"- Missing-data strategy: {plan['missing_data_strategy']}")

    with tab_ops:
        col1, col2 = st.columns(2, gap="large")
        with col1:
            st.markdown("### Visit Schedule")
            for visit in plan["visit_schedule"]:
                st.write(f"- {visit['visit_name']} — {visit['window']}")
            st.markdown("### Timeline")
            for item in plan["timeline"]:
                st.write(f"- {item['name']} — {item['duration']}")
        with col2:
            st.markdown("### Regulatory Strategy")
            st.write(plan["regulatory_strategy"]["fda_pathway"])
            st.write(plan["regulatory_strategy"]["ema_considerations"])
            st.write(plan["regulatory_strategy"]["pmda_considerations"])
            st.markdown("### Risk Mitigation")
            for risk in plan["risk_mitigation"]:
                st.write(f"- {risk['name']}: {risk['mitigation']}")

    with tab_internal:
        st.caption(
            "This section keeps the internal reviewer output available for debugging, but it is no longer a main demo panel."
        )
        with st.expander("Critic output", expanded=False):
            st.json(result["critic_output"])
        with st.expander("Execution trace", expanded=False):
            for line in _load_log_messages(result["log_path"]):
                st.write(f"- {line}")


def main() -> None:
    _inject_styles()

    if "orchestrator" not in st.session_state:
        st.session_state.orchestrator = TrialPlanningOrchestrator()
    if "qc_preview" not in st.session_state:
        st.session_state.qc_preview = None
    if "plan_result" not in st.session_state:
        st.session_state.plan_result = None

    st.markdown(
        """
        <div class="hero">
          <h1>AccelP3 Clinical Trial Planner</h1>
          <p>
            This demo turns a plain-language clinical question into a literature-checked Phase 3 trial plan.
            The workflow first normalizes the hypothesis, then runs PubMed-based literature QC, and only then
            generates the full plan.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="section-card">
          <div class="section-label">Step 1</div>
          <div class="section-title">Enter the scientific question</div>
          <div class="section-copy">
            Paste a clinical planning question in natural language, ideally including the Phase 2 context.
          </div>
        """,
        unsafe_allow_html=True,
    )

    question = st.text_area(
        "Clinical question",
        value=(
            st.session_state.get("question_draft")
            or "We want to design a Phase 3 clinical trial for oseltamivir in influenza."
        ),
        height=180,
        label_visibility="collapsed",
    )
    st.session_state.question_draft = question

    action_col1, action_col2 = st.columns([1, 1], gap="small")
    with action_col1:
        if st.button("Run Literature QC", type="primary", use_container_width=True) and question.strip():
            with st.spinner("Running intake and literature QC..."):
                st.session_state.qc_preview = st.session_state.orchestrator.run_intake_and_qc(question)
                st.session_state.plan_result = None
    with action_col2:
        if st.button("Generate Full Trial Plan", use_container_width=True, disabled=not st.session_state.qc_preview) and question.strip():
            with st.spinner("Generating the full trial plan..."):
                result = st.session_state.orchestrator.run(question)
                st.session_state.plan_result = result.model_dump()

    st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.qc_preview:
        preview = st.session_state.qc_preview
        st.markdown(
            """
            <div class="section-card">
              <div class="section-label">Step 2</div>
              <div class="section-title">Literature QC comes first</div>
              <div class="section-copy">
                Before generating a full plan, inspect the intake fields, novelty signal, search strategy, and retrieved evidence.
              </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="metric-strip">
              <div class="metric-box"><div class="label">Disease</div><div class="value">{preview['intake']['disease']}</div></div>
              <div class="metric-box"><div class="label">Intervention</div><div class="value">{preview['intake']['intervention']}</div></div>
              <div class="metric-box"><div class="label">Endpoint</div><div class="value">{preview['intake']['endpoint']}</div></div>
              <div class="metric-box"><div class="label">Novelty Signal</div><div class="value">{preview['literature_qc']['novelty_signal']}</div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        queries = []
        for ref_item in preview["literature_qc"]["references"]:
            query = (ref_item.get("matched_query") or "").strip()
            if query and query not in queries:
                queries.append(query)

        col_q1, col_q2 = st.columns([0.95, 1.05], gap="large")
        with col_q1:
            st.markdown("### Search Strategy")
            if queries:
                for idx, query in enumerate(queries, start=1):
                    st.markdown(
                        f'<div class="query-box"><div class="query-label">Query {idx}</div><code>{query}</code></div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No matched queries were stored for this preview.")

        with col_q2:
            st.markdown("### Retrieved Evidence")
            for reference in preview["literature_qc"]["references"][:4]:
                _render_reference(reference)

        st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.plan_result:
        result = st.session_state.plan_result
        st.markdown(
            """
            <div class="section-card">
              <div class="section-label">Step 3</div>
              <div class="section-title">Full trial plan</div>
              <div class="section-copy">
                This main view is optimized for presentation: read the evidence-backed plan first, and keep the internal critic only as a secondary expandable section.
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _render_plan_overview(result)
        _render_design_tabs(result)


if __name__ == "__main__":
    main()
