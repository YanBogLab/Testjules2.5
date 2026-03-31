from __future__ import annotations

from pathlib import Path
from typing import Any
import json

from .exceptions import SpecError
from .models import (
    AgentSpec,
    AgentSystemSpec,
    AgentTemplate,
    GoalSpec,
    LLMProfile,
    MemorySpec,
    PackageMetadata,
    PolicySpec,
    ToolOperation,
    ToolSafety,
    ToolSpec,
    WorkflowSpec,
)

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    yaml = None


class SpecLoader:
    """Load JSON or YAML specs into typed dataclasses."""

    @staticmethod
    def load_file(path: str | Path) -> AgentSystemSpec:
        spec_path = Path(path)
        raw_text = spec_path.read_text(encoding="utf-8")
        if spec_path.suffix.lower() == ".json":
            payload = json.loads(raw_text)
        elif spec_path.suffix.lower() in {".yaml", ".yml"}:
            if yaml is None:
                raise SpecError("PyYAML is required to load YAML specifications.")
            payload = yaml.safe_load(raw_text)
        else:
            raise SpecError(f"Unsupported spec extension: {spec_path.suffix}")
        if not isinstance(payload, dict):
            raise SpecError("Top-level spec must be an object.")
        return SpecLoader.from_dict(payload)

    @staticmethod
    def from_dict(payload: dict[str, Any]) -> AgentSystemSpec:
        try:
            package_data = payload["package"]
            llm_data = payload["llm"]["default_provider"]
            llm_profiles = payload.get("llm", {}).get("profiles", {})
            goal_data = payload["goal"]
        except KeyError as exc:
            raise SpecError(f"Missing required field: {exc.args[0]}") from exc

        spec = AgentSystemSpec(
            spec_version=str(payload.get("spec_version", "1.0")),
            package=PackageMetadata(**package_data),
            llm_default=LLMProfile(**llm_data),
            llm_profiles={key: LLMProfile(**value) for key, value in llm_profiles.items()},
            goal=GoalSpec(**goal_data),
            tools=[SpecLoader._tool_from_dict(item) for item in payload.get("tools", [])],
            templates=[AgentTemplate(**item) for item in payload.get("templates", [])],
            agents=[AgentSpec(**item) for item in payload.get("agents", [])],
            workflows=[WorkflowSpec(**item) for item in payload.get("workflows", [])],
            policies=PolicySpec(**payload.get("policies", {})),
            memory=MemorySpec(**payload.get("memory", {})),
            observability=payload.get("observability", {}),
            deployment=payload.get("deployment", {}),
            raw=payload,
        )
        return spec

    @staticmethod
    def _tool_from_dict(item: dict[str, Any]) -> ToolSpec:
        operations = []
        for operation in item.get("operations", []):
            side_effect = operation.get("side_effect", ToolSafety.READ_ONLY)
            operations.append(
                ToolOperation(
                    id=operation["id"],
                    description=operation.get("description", operation["id"]),
                    side_effect=ToolSafety(side_effect),
                    requires_approval=operation.get("requires_approval", False),
                )
            )
        return ToolSpec(
            id=item["id"],
            type=item["type"],
            description=item.get("description", item["id"]),
            safety=ToolSafety(item.get("safety", ToolSafety.READ_ONLY)),
            operations=operations,
            config=item.get("config", {}),
        )
