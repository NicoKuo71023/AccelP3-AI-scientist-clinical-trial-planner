# AccelP3 AI Scientist Clinical Trial Planner

AccelP3 is an AI-assisted clinical trial planning system that turns a plain-language scientific question into an evidence-informed Phase 3 trial plan.

This repository is not a single-prompt demo. It is a multi-step workflow with:

- structured intake
- literature quality control with PubMed retrieval
- abstract-aware evidence grounding
- trial-plan generation
- reviewer-style critique
- bounded revision loops
- run logging for debugging and demos

The current use case is influenza antiviral planning, but the architecture is intended to be extensible to other therapeutic areas.

## What The System Does

Given a question such as:

> "Design a Phase 3 clinical trial for oseltamivir in influenza based on Phase 2 evidence showing improvement in time to alleviation of illness."

the system will:

1. extract the disease, intervention, endpoint, and Phase 2 context
2. retrieve related studies from PubMed
3. pull abstract-level evidence for the top-ranked references
4. generate a structured Phase 3 trial plan
5. critique the plan for scientific, statistical, and regulatory issues
6. revise the plan if needed, up to a configurable number of rounds

## Core Workflow

```text
User Question
  -> Intake
  -> Literature QC
  -> Planner
  -> Critic
  -> Revision Loop
  -> Final TrialPlanningResult
```

This workflow is coordinated in:

- `src/ai_scientist_trial_planner/orchestrator.py`

## Architecture

### 1. Intake

The intake step converts free-text input into a structured hypothesis object. It extracts fields such as:

- disease
- intervention
- endpoint
- Phase 2 evidence summary
- target phase

The output is validated before it is passed downstream.

### 2. Literature QC

The Literature QC module queries PubMed using targeted retrieval strategies, prioritizes precedent-like studies, and pulls abstract-level content when available.

Its responsibilities currently include:

- query generation
- PubMed search
- PMID resolution
- abstract retrieval
- reference reranking
- novelty signal generation

Important detail: the planner is no longer grounded only on citation titles. It now receives abstract-level evidence for the highest-priority references.

Main implementation:

- `src/ai_scientist_trial_planner/agents/literature_qc.py`

### 3. Planner

The planner is a structured-output LLM component that generates a Phase 3 trial plan rather than a free-form essay.

The plan includes sections such as:

- population
- inclusion and exclusion criteria
- treatment arms
- estimand
- endpoints
- sample size rationale
- visit schedule
- timeline
- budget buckets
- regulatory strategy
- risk mitigation
- literature basis

The planner supports both:

- draft generation
- revision based on critic feedback

Main implementation:

- `src/ai_scientist_trial_planner/agents/phase3_planner.py`

### 4. Critic

The critic is designed as a reviewer, not as a rewriter.

It inspects the plan for issues such as:

- endpoint and estimand consistency
- sample-size rationale completeness
- analysis-population clarity
- missing-data handling
- regulatory readiness
- literature traceability

It returns structured findings with:

- field-level issue locations
- severity
- explanation
- revision instructions

Main implementation:

- `src/ai_scientist_trial_planner/agents/feasibility_critic.py`

### 5. Revision Loop

If the critic does not return `PASS`, the orchestrator can send the plan back to the planner for revision.

This loop is bounded by:

- `MAX_REVISION_ROUNDS`

The default is controlled through environment configuration.

## Data Models

All core stages use structured schemas defined in:

- `src/ai_scientist_trial_planner/schemas.py`

Key models include:

- `HypothesisIntake`
- `Reference`
- `LiteratureQCResult`
- `TrialPlan`
- `CriticOutput`
- `TrialPlanningResult`

Using schemas instead of free-form text makes the system easier to:

- test
- debug
- revise
- surface in the UI

## Logging And Debugging

Each run produces structured logs that capture:

- stage transitions
- request and response milestones
- revision rounds
- critic verdicts
- error states

This is implemented in:

- `src/ai_scientist_trial_planner/run_logging.py`

Run logs are especially useful for:

- reviewing why a plan passed or failed
- debugging planner/critic disagreements
- driving frontend workflow updates

## Frontend

The active frontend is the Loveable-based app in:

- `frontend/loveable_source`

It is connected to the live backend and uses:

- `POST /api/qc`
- `POST /api/plan`
- `GET /api/jobs/:id`

The frontend is designed as a research workspace rather than a generic chatbot dashboard. It supports:

- scientific question entry
- literature QC review before full plan generation
- evidence reading
- trial plan reading
- workflow progress and thinking updates

Legacy static frontend artifacts in the root `frontend/` folder are not the primary app and are excluded from Git in this repository setup.

## Backend API

The demo API server lives in:

- `src/ai_scientist_trial_planner/demo_server.py`

Available endpoints:

- `POST /api/qc`
- `POST /api/plan`
- `GET /api/jobs/<id>`

## Tech Stack

### Backend

- Python
- requests
- pydantic
- pydantic-settings
- OpenAI Responses API
- PubMed E-utilities API

### Frontend

- React
- Vite
- TypeScript
- Tailwind CSS
- shadcn/ui-style component structure

### External APIs

- OpenAI for intake, planning, and critique
- PubMed for literature retrieval and abstract-level evidence

## Setup

### 1. Create and sync the environment

Using `uv`:

```powershell
uv venv .venv
uv sync --extra dev
```

Or using Python directly:

```powershell
python -m venv .venv
```

### 2. Activate the environment

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Then fill in the required values such as:

- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `OPENAI_CRITIC_MODEL`
- `PUBMED_API_KEY`
- `PUBMED_TOOL`
- `PUBMED_EMAIL`

## Running The Backend Demo Server

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start_demo_server.ps1
```

Default backend URL:

```text
http://127.0.0.1:8010/
```

## Running The Frontend

Go to the Loveable frontend source:

```powershell
cd .\frontend\loveable_source
```

Install dependencies:

```powershell
npm install
```

Start the dev server:

```powershell
npm run dev
```

Default frontend URL:

```text
http://localhost:8080/
```

## Running Tests

```powershell
$env:PYTHONUTF8='1'
$env:PYTEST_ADDOPTS='--basetemp=.pytest_tmp'
.\.venv\Scripts\python.exe -m pytest tests\test_smoke.py
```

The smoke tests cover key workflow behavior including:

- orchestrator execution
- literature QC retrieval
- planner/critic loop behavior
- revision handling
- abstract retrieval

## Current Strengths

- clear multi-stage architecture
- schema-based outputs
- abstract-aware literature grounding
- bounded planner/critic revision loop
- run-level logs for debugging and demos
- working frontend-backend integration

## Current Limitations

- literature grounding is still abstract-level, not full-text
- precedent retrieval still needs improvement for some disease-specific scenarios
- planner and critic can still stall on narrow methodological disagreements
- model and network reliability affect run stability

## Suggested Next Improvements

1. stronger precedent retrieval for pivotal outpatient efficacy studies
2. structured evidence extraction from abstracts into planner-ready fields
3. tighter grounding of sample-size assumptions and endpoint precedents
4. further reduction of critic false positives in focused review mode

## Repository Notes

This repository intentionally excludes:

- local virtual environments
- `.env`
- logs
- caches
- editor settings
- frontend dependency folders
- temporary build artifacts
- legacy frontend exports and zip bundles

This keeps the Git history cleaner and prevents private or machine-specific files from being pushed.
