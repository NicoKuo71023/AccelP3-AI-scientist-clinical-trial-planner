import json
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ai_scientist_trial_planner.orchestrator import TrialPlanningOrchestrator


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _message_for_event(stage: str, event: str, payload: dict[str, Any] | None) -> str | None:
    payload = payload or {}
    if stage == "orchestrator" and event == "run_started":
        return "I am framing your clinical question and setting up the planning workflow."
    if stage == "orchestrator" and event == "qc_preview_started":
        return "I am preparing the literature-quality check before generating the full trial plan."
    if stage == "intake" and event == "request_built":
        return "I am extracting the disease, intervention, endpoint, and Phase 2 signal from your question."
    if stage == "intake" and event == "intake_generated":
        return "I normalized your hypothesis into structured trial-planning inputs."
    if stage == "literature_qc" and event == "pubmed_search_completed":
        return f"I searched PubMed for closely related work using: {payload.get('query', 'your clinical query')}."
    if stage == "literature_qc" and event == "references_resolved":
        return "I ranked the most relevant prior studies and assembled the novelty signal."
    if stage == "literature_qc" and event == "qc_completed":
        return "The literature QC step is complete, so you can review prior work before plan generation."
    if stage == "planner" and event == "request_built":
        if payload.get("mode") == "revision":
            return "I am revising the trial plan to address the critic feedback."
        return "I am drafting the Phase 3 trial plan using the structured intake and literature context."
    if stage == "planner" and event == "plan_generated":
        if payload.get("mode") == "revision":
            return "I produced a revised plan and tightened the sections the critic challenged."
        return "I generated the first end-to-end Phase 3 plan draft."
    if stage == "critic" and event == "request_built":
        return "I am reviewing the plan for estimand quality, endpoint rigor, statistical assumptions, and regulatory readiness."
    if stage == "critic" and event == "critique_generated":
        verdict = str(payload.get("verdict", "")).upper()
        if verdict == "PASS":
            return "The critic accepted the plan without blocking issues."
        return f"The critic found issues that require another pass. Current verdict: {verdict}."
    if stage == "orchestrator" and event == "revision_requested":
        focus_fields = payload.get("focus_fields", [])
        if focus_fields:
            return f"I am looping back to revise the plan around: {', '.join(focus_fields[:4])}."
        return "I am sending the plan back for another revision round."
    if stage == "orchestrator" and event == "guardrails_applied":
        return "I normalized the draft against influenza-specific clinical-trial guardrails."
    if stage == "orchestrator" and event == "max_revision_rounds_reached":
        return "I hit the revision limit and am returning the best available version."
    if stage == "orchestrator" and event == "run_failed":
        return f"I hit an error while running the workflow: {payload.get('message', 'unknown error')}."
    return None


def _progress_for_event(stage: str, event: str) -> int:
    if stage == "intake":
        return 15 if event == "request_built" else 25
    if stage == "literature_qc":
        return 40 if event == "pubmed_search_completed" else 50
    if stage == "planner":
        return 65 if event == "request_built" else 78
    if stage == "critic":
        return 86 if event == "request_built" else 94
    if stage == "orchestrator" and event in {"guardrails_applied", "revision_requested"}:
        return 90
    return 5


@dataclass
class JobState:
    job_id: str
    question: str
    status: str = "queued"
    progress: int = 0
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)
    messages: list[dict[str, Any]] = field(default_factory=list)
    result: dict[str, Any] | None = None
    error: str | None = None
    log_path: str | None = None

    def add_event(self, event_record: dict[str, Any]) -> None:
        self.updated_at = _now()
        self.status = "running"
        self.progress = max(self.progress, _progress_for_event(event_record["stage"], event_record["event"]))
        message = _message_for_event(
            event_record["stage"],
            event_record["event"],
            event_record.get("payload"),
        )
        if message:
            self.messages.append(
                {
                    "timestamp": event_record["timestamp"],
                    "stage": event_record["stage"],
                    "event": event_record["event"],
                    "text": message,
                }
            )


class DemoJobRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, JobState] = {}

    def create(self, question: str) -> JobState:
        job = JobState(job_id=datetime.now().strftime("%H%M%S%f"), question=question)
        with self._lock:
            self._jobs[job.job_id] = job
        return job

    def get(self, job_id: str) -> JobState | None:
        with self._lock:
            return self._jobs.get(job_id)


REGISTRY = DemoJobRegistry()


def _run_full_job(job: JobState) -> None:
    orchestrator = TrialPlanningOrchestrator()

    def callback(event_record: dict[str, Any]) -> None:
        job.add_event(event_record)

    try:
        result = orchestrator.run(job.question, event_callback=callback)
        job.status = "success"
        job.progress = 100
        job.result = result.model_dump()
        job.log_path = result.log_path
        job.updated_at = _now()
        job.messages.append(
            {
                "timestamp": _now(),
                "stage": "orchestrator",
                "event": "completed",
                "text": "The full workflow finished successfully and the trial plan is ready to review.",
            }
        )
    except Exception as exc:
        job.status = "error"
        job.error = f"{type(exc).__name__}: {exc}"
        job.updated_at = _now()
        job.messages.append(
            {
                "timestamp": _now(),
                "stage": "orchestrator",
                "event": "failed",
                "text": f"The workflow stopped with an error: {job.error}",
            }
        )


class DemoRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(PROJECT_ROOT), **kwargs)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.path = "/frontend/"
            return super().do_GET()

        if parsed.path.startswith("/api/jobs/"):
            job_id = parsed.path.split("/")[-1]
            job = REGISTRY.get(job_id)
            if not job:
                return self._write_json({"error": "Job not found"}, status=HTTPStatus.NOT_FOUND)
            return self._write_json(
                {
                    "job_id": job.job_id,
                    "status": job.status,
                    "progress": job.progress,
                    "created_at": job.created_at,
                    "updated_at": job.updated_at,
                    "messages": job.messages,
                    "result": job.result,
                    "error": job.error,
                    "log_path": job.log_path,
                }
            )

        return super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        body = self.rfile.read(int(self.headers.get("Content-Length", "0") or "0"))
        payload = json.loads(body.decode("utf-8") or "{}")
        question = (payload.get("question") or "").strip()

        if not question:
            return self._write_json({"error": "question is required"}, status=HTTPStatus.BAD_REQUEST)

        if parsed.path == "/api/qc":
            try:
                orchestrator = TrialPlanningOrchestrator()
                preview = orchestrator.run_intake_and_qc(question)
                return self._write_json(preview)
            except Exception as exc:
                return self._write_json(
                    {"error": f"{type(exc).__name__}: {exc}"},
                    status=HTTPStatus.INTERNAL_SERVER_ERROR,
                )

        if parsed.path == "/api/plan":
            job = REGISTRY.create(question)
            worker = threading.Thread(target=_run_full_job, args=(job,), daemon=True)
            worker.start()
            return self._write_json(
                {
                    "job_id": job.job_id,
                    "status": job.status,
                    "progress": job.progress,
                    "messages": job.messages,
                },
                status=HTTPStatus.ACCEPTED,
            )

        return self._write_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def _write_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main(host: str = "127.0.0.1", port: int = 8010) -> None:
    server = ThreadingHTTPServer((host, port), DemoRequestHandler)
    print(f"Demo server running at http://{host}:{port}/frontend/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
