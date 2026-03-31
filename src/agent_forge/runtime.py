from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from .models import CompiledProject


@dataclass(slots=True)
class RuntimeEvent:
    timestamp: str
    event_type: str
    payload: dict[str, Any]


@dataclass(slots=True)
class RunResult:
    run_id: str
    status: str
    completed_tasks: list[str] = field(default_factory=list)
    outputs: dict[str, Any] = field(default_factory=dict)
    events: list[RuntimeEvent] = field(default_factory=list)


class InMemoryRuntime:
    """A deterministic runtime simulator for generated packages."""

    def execute(self, project: CompiledProject, run_id: str = "run-local") -> RunResult:
        result = RunResult(run_id=run_id, status="completed")
        self._emit(result, "run.started", {"package": project.spec.package.name})
        for batch in project.orchestration.batches:
            self._emit(result, "batch.started", {"batch_id": batch.id, "task_ids": batch.task_ids})
            for task_id in batch.task_ids:
                task = next(task for task in project.task_graph if task.id == task_id)
                result.completed_tasks.append(task.id)
                result.outputs[task.id] = {
                    "title": task.title,
                    "verification": task.verification,
                    "status": "ok",
                }
                self._emit(result, "task.completed", {"task_id": task.id, "title": task.title})
            self._emit(result, "batch.completed", {"batch_id": batch.id})
        self._emit(result, "run.completed", {"completed_tasks": result.completed_tasks})
        return result

    @staticmethod
    def _emit(result: RunResult, event_type: str, payload: dict[str, Any]) -> None:
        result.events.append(
            RuntimeEvent(
                timestamp=datetime.now(timezone.utc).isoformat(),
                event_type=event_type,
                payload=payload,
            )
        )
