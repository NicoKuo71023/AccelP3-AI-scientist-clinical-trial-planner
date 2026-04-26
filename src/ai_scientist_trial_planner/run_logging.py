import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from pydantic import BaseModel


def _to_jsonable(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_jsonable(item) for item in value]
    return value


@dataclass
class RunLogger:
    """Collect structured run events and persist one JSON log file per pipeline execution."""

    logs_dir: Path
    run_id: str = field(default_factory=lambda: uuid4().hex[:12])
    started_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds")
    )
    events: list[dict[str, Any]] = field(default_factory=list)
    on_event: Callable[[dict[str, Any]], None] | None = None

    def __post_init__(self) -> None:
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    @property
    def log_path(self) -> Path:
        return self.logs_dir / f"{self.started_at.replace(':', '-').replace('+00:00', 'Z')}_{self.run_id}.json"

    def log_event(self, stage: str, event: str, payload: Any | None = None) -> None:
        """Append a structured event to the in-memory run log."""
        event_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "stage": stage,
            "event": event,
            "payload": _to_jsonable(payload) if payload is not None else None,
        }
        self.events.append(event_record)
        if self.on_event:
            self.on_event(event_record)

    def finalize(self, status: str, result: Any | None = None, error: str | None = None) -> str:
        """Persist the full run log to disk and return the written file path."""
        document = {
            "run_id": self.run_id,
            "started_at": self.started_at,
            "finished_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "status": status,
            "events": self.events,
            "result": _to_jsonable(result) if result is not None else None,
            "error": error,
        }
        self.log_path.write_text(json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8")
        return str(self.log_path)
