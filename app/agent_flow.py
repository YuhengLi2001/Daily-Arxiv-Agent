from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any
from uuid import uuid4


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(slots=True)
class AgentStep:
    agent: str
    action: str
    status: str
    started_at: str = field(default_factory=utc_now_iso)
    ended_at: str | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def finish(self, status: str, **details: Any) -> None:
        self.status = status
        self.ended_at = utc_now_iso()
        if details:
            self.details.update(details)


@dataclass(slots=True)
class WorkflowTrace:
    workflow_name: str
    run_id: str = field(default_factory=lambda: uuid4().hex[:12])
    created_at: str = field(default_factory=utc_now_iso)
    steps: list[AgentStep] = field(default_factory=list)

    def start_step(self, agent: str, action: str, **details: Any) -> AgentStep:
        step = AgentStep(agent=agent, action=action, status="in_progress", details=details)
        self.steps.append(step)
        return step

    def save(self, path: Path) -> Path:
        payload = {
            "workflow_name": self.workflow_name,
            "run_id": self.run_id,
            "created_at": self.created_at,
            "steps": [asdict(step) for step in self.steps],
        }
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path
