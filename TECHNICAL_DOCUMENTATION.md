# Technical Documentation

## AI Scientist for Phase 3 Clinical Trial Planning

---

## 1. Introduction

Designing a Phase 3 clinical trial requires more than writing a study idea in natural language. A usable trial plan must convert a hypothesis into an operational design that includes a clearly defined population, endpoint logic, estimand strategy, sample size assumptions, regulatory considerations, and execution details such as timeline and visit schedule.

In practice, this process is slow because the required information is distributed across:

- prior clinical evidence
- disease-area conventions
- regulatory guidance
- historical trial precedents
- operational constraints

This project implements an AI-driven trial-planning workflow that transforms a natural-language clinical hypothesis into a structured, evidence-informed Phase 3 trial plan. The system is designed as a multi-step pipeline rather than a single prompt. Each stage performs a separate technical function:

1. interpret the user’s question
2. retrieve relevant literature
3. generate a structured Phase 3 plan
4. critique the plan and request revisions when needed

The current implementation is focused on translational medicine and late-stage antiviral trial planning, but the architecture is designed so that literature retrieval, planning logic, critique rules, and frontend presentation can be iterated independently.

---

## 2. System Objective

The system accepts:

- a natural-language clinical hypothesis
- optional early-phase evidence embedded in the prompt

and produces:

- a structured Phase 3 trial plan
- a literature quality-control result
- a reviewer-style critique
- a revision trace recorded in execution logs

The target is not autonomous execution of a clinical trial. The target is a reviewable planning artifact that is:

- more structured than free-form LLM output
- more evidence-aware than a generic prompt response
- more debuggable than a monolithic black-box generation step

---

## 3. Problem Framing

The system addresses three common failure modes in clinical-planning demos:

### 3.1 Free-form hallucinated planning

A generic LLM can generate plausible-sounding protocol text, but without schema constraints it often:

- changes endpoint definitions across sections
- invents unsupported sample size numbers
- drifts away from the user-specified intervention
- mixes operational assumptions with statistical assumptions

### 3.2 Citation-only grounding

Many systems retrieve literature titles or links but do not actually incorporate article content into the generation step. This weakens downstream traceability because the model still relies mostly on latent prior knowledge.

### 3.3 No explicit reviewer loop

A single generation pass may produce a complete-looking plan, but no formal mechanism exists to identify:

- endpoint-estimand inconsistencies
- unsupported effect-size assumptions
- weak regulatory precedent
- missing intercurrent-event handling

This project addresses those problems with structured outputs, abstract-aware literature retrieval, and a planner-critic revision loop.

---

## 4. Method Overview

The pipeline is orchestrated as a sequence of structured transformations:

```text
User Question
    ↓
Intake Extraction
    ↓
Literature QC
    ↓
Trial Planner
    ↓
Trial Critic
    ↓
Revision Loop
    ↓
Final TrialPlanningResult
```

The overall controller is the `TrialPlanningOrchestrator`, which coordinates component execution and maintains a bounded revision loop.

---

## 5. Methods

## 5.1 Structured Intake Extraction

The first stage converts raw user input into a normalized intake object.

### Input

- natural-language clinical hypothesis
- embedded Phase 2 summary or supporting narrative

### Output

`HypothesisIntake`

Fields currently include:

- `disease`
- `intervention`
- `endpoint`
- `phase2_report`
- `target_phase`

### Technical implementation

The intake stage uses the OpenAI Responses API with strict JSON-schema output. The system prompt asks the model to extract a constrained set of planning fields rather than return a prose summary. The output is validated with Pydantic to ensure downstream components always receive a stable object.

### Rationale

This step reduces ambiguity early. Instead of allowing every later stage to independently interpret the user’s wording, the pipeline creates a normalized representation that can be reused across literature search, planning, and critique.

---

## 5.2 Literature Quality Control

The second stage performs literature-oriented evidence gathering. This stage has evolved from title-only retrieval to abstract-aware retrieval.

### Objectives

The literature QC step is designed to answer two questions:

1. Has similar work already been done?
2. What prior evidence should be shown to the planner as planning context?

### Retrieval source

The current implementation uses PubMed E-utilities:

- `esearch`
- `esummary`
- `efetch`

### Current retrieval flow

1. Build one or more candidate PubMed queries from the intake object
2. Collect PMIDs from `esearch`
3. Retrieve metadata via `esummary`
4. Retrieve abstract content via `efetch`
5. Build a structured `LiteratureQCResult`

### Query strategy

The query system is deliberately multi-stage rather than one-shot.

There are two levels of retrieval logic:

- generic query building from intervention + disease + optional endpoint keywords
- disease/intervention-specific precedent queries for important cases such as oseltamivir/influenza

The system now includes:

- broad fallback queries
- outpatient/placebo/randomized queries
- precedent-oriented queries using known antiviral endpoint language
- author/journal-focused queries for known historical references

### Output

`LiteratureQCResult`

It includes:

- `novelty_signal`
- `references`

Each `Reference` now includes:

- `title`
- `source`
- `url`
- `pmid`
- `abstract`
- `matched_query`

### Reference reranking

Retrieved papers are not used in raw PubMed order. The system applies a heuristic reranker to prioritize likely precedent studies over less useful but still related articles.

The reranker boosts references containing signals such as:

- oseltamivir
- influenza
- outpatient
- randomized
- placebo
- time to alleviation
- symptom endpoints

The reranker demotes articles dominated by signals such as:

- review
- systematic review
- meta-analysis
- prophylaxis
- pregnancy
- infants
- resistance
- combination therapy

### Limitation

The literature step currently uses abstracts and metadata, not full-text PDFs. This is a meaningful improvement over title-only retrieval, but it is not yet a full evidence-extraction engine.

---

## 5.3 Schema-Constrained Trial Planning

The planner stage generates a full structured Phase 3 trial plan.

### Input

- original user question
- `HypothesisIntake`
- `LiteratureQCResult`

### Output

`TrialPlan`

This schema includes:

- core hypothesis framing
- population and eligibility
- estimand
- treatment arms
- randomization and blinding
- primary and secondary endpoints
- sample size rationale
- timeline
- analysis populations
- interim analysis
- missing data strategy
- subgroup analyses
- visit schedule
- budget buckets
- regulatory strategy
- risk mitigation
- assumptions
- literature basis

### Technical implementation

The planner uses the OpenAI Responses API with strict JSON-schema output derived from the Pydantic `TrialPlan` model.

There are two planner modes:

1. `run(...)`
   produces the initial draft
2. `revise(...)`
   revises an existing plan using critic feedback

### Prompt design principles

The planner prompt is structured around:

- critical requirements
- important requirements
- best-effort requirements
- conflict-resolution rules
- negative constraints

The planner is explicitly instructed to:

- preserve the intervention specified by intake
- avoid inventing unsupported precise values
- ground major design decisions in literature basis
- consolidate intercurrent-event handling in the estimand

### Why schema-constrained planning matters

This architecture prevents the system from degenerating into a single long proposal paragraph. It forces the model to separate:

- endpoint definition
- statistical assumptions
- operational planning
- regulatory logic

This separation is essential for later critique.

---

## 5.4 Critic-Based Review

The critic stage evaluates the generated plan as a reviewer rather than a rewriter.

### Input

- `TrialPlan`
- `HypothesisIntake`
- `LiteratureQCResult`

### Output

`CriticOutput`

It includes:

- `verdict`
- `findings`
- `critical_count`
- `important_count`
- `minor_count`
- `revision_instructions`
- `scientific_validity`
- `regulatory_readiness`

### Critic philosophy

The critic does not produce a new plan. Instead, it identifies:

- where the plan is weak
- how severe the weakness is
- which field should be revised
- what the planner should fix next

### Review categories

Current critic behavior is focused on:

- endpoint-estimand consistency
- sample-size traceability
- regulatory precedent
- analysis population definition
- missing-data strategy quality
- literature support adequacy

### Severity levels

- `critical`
  blocking scientific or regulatory issues
- `important`
  non-blocking but meaningful design weakness
- `minor`
  secondary completeness or quality improvements

### Important limitation

The critic currently uses focused review context in later rounds to reduce prompt size. This saves tokens and avoids timeout, but if the focused context is too narrow it can create false-positive findings when the critic cannot see fields that are actually present in the full plan.

This is currently one of the main technical bottlenecks in the system.

---

## 5.5 Revision Loop

The planner and critic are connected by a bounded revision loop.

### Loop logic

1. Generate draft plan
2. Review with critic
3. If verdict is not `PASS`, build revision instructions
4. Send prior plan + critic output back into planner
5. Repeat until:
   - `PASS`, or
   - `MAX_REVISION_ROUNDS` is reached

### Why bounded loops are used

Unbounded revision loops are risky because:

- the planner and critic may deadlock on the same issue
- cost and latency increase sharply
- errors become harder to debug

The current system uses a configured revision cap rather than “revise until success forever.”

---

## 6. Data Models

The data layer is defined in `schemas.py` using Pydantic.

This choice provides:

- validation
- type stability
- model-to-JSON-schema conversion
- compatibility with strict structured outputs

The schema layer is a core technical choice in this project. It allows the system to behave like a structured workflow rather than a free-form chat session.

---

## 7. Logging and Observability

Each run produces a JSON log file under `logs/`.

The logging system records:

- run start
- step entry
- step completion
- planner/critic round progression
- revision requests
- terminal success or failure

This makes the system traceable and helps identify whether failures come from:

- retrieval quality
- planner generation
- critic evaluation
- network/API instability

The same events are also used by the frontend to generate human-readable “thinking” messages during live demo execution.

---

## 8. Frontend and Demo Server

The repository includes a lightweight frontend for demonstration.

### Frontend goals

The UI is designed to show:

1. the user’s input
2. literature QC before planning
3. the full trial plan
4. progress messages while the workflow is running

### Technical setup

- frontend: static Vue-based application
- backend demo API: Python `ThreadingHTTPServer`

### API endpoints

- `POST /api/qc`
  runs intake + literature QC only
- `POST /api/plan`
  launches the full workflow asynchronously
- `GET /api/jobs/<id>`
  polls status, thinking updates, and final results

This design keeps the frontend simple while preserving the actual back-end workflow.

---

## 9. Current Strengths

The current technical base is strong in several areas:

- clear modular decomposition
- structured outputs
- working planner/critic loop
- log-based observability
- real PubMed integration
- abstract-aware grounding
- frontend demo support

This means the project already operates as a real technical MVP, not just a concept demo.

---

## 10. Current Technical Limitations

The main technical limitations are now more specific.

### 10.1 Literature retrieval quality

The system is better than title-only retrieval, but it still does not always retrieve the most useful pivotal outpatient precedent trials for planning assumptions.

### 10.2 Evidence extraction depth

Although abstract text is available to the planner, the system does not yet convert literature into a structured evidence table containing:

- placebo median TTA
- treatment median TTA
- hazard ratio
- endpoint definition
- analysis population precedent

This limits how reliably the planner can produce traceable assumptions.

### 10.3 Critic context compression

The critic’s focused-review mode may omit fields that are present in the full plan, creating false-positive “cannot verify” findings.

### 10.4 Revision-loop convergence

Increasing revision rounds alone does not always solve the problem. In some cases, the system reaches a stable but unresolved pattern of:

- one critical issue
- two important issues

This indicates that the planner is not necessarily failing completely; instead, the planner and critic may be blocked by one unresolved representational issue.

---

## 11. Future Work

The most important next improvements are:

1. stronger precedent-oriented literature retrieval
2. abstract-to-evidence structured extraction
3. better endpoint-estimand consistency enforcement in planner output
4. richer critic context in focused-review rounds
5. more explicit stagnation detection in revision loops

These changes are expected to improve pass rates more than simply adding more revision rounds.

---

## 12. Conclusion

This project implements a structured AI workflow for clinical trial planning rather than a single-prompt generation system.

Its main technical contributions are:

- schema-constrained trial-plan generation
- PubMed-backed literature QC with abstract retrieval
- critic-based revision loop
- run-level logging and demo observability

The current MVP already supports end-to-end execution, but its main bottlenecks now lie in evidence precision, critic context design, and loop convergence rather than in basic application scaffolding.
