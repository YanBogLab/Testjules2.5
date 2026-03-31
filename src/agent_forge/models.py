from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Any
import json


class ToolSafety(str, Enum):
    READ_ONLY = "read_only"
    BOUNDED_WRITE = "bounded_write"
    EXTERNAL_SIDE_EFFECT = "external_side_effect"
    PRIVILEGED = "privileged"
    DESTRUCTIVE = "destructive"


@dataclass(slots=True)
class LLMProfile:
    model: str
    base_url: str | None = None
    api_key_env: str | None = None
    temperature: float = 0.1
    timeout_seconds: int = 120
    max_retries: int = 3
    capability_labels: list[str] = field(default_factory=list)


@dataclass(slots=True)
class GoalSpec:
    mission: str
    success_criteria: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    inputs: dict[str, Any] = field(default_factory=dict)
    outputs: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ToolOperation:
    id: str
    description: str
    side_effect: ToolSafety = ToolSafety.READ_ONLY
    requires_approval: bool = False


@dataclass(slots=True)
class ToolSpec:
    id: str
    type: str
    description: str
    safety: ToolSafety = ToolSafety.READ_ONLY
    operations: list[ToolOperation] = field(default_factory=list)
    config: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class AgentTemplate:
    id: str
    role: str
    responsibilities: list[str] = field(default_factory=list)
    reasoning_style: str = "balanced"
    behavior_rules: list[str] = field(default_factory=list)
    planning_policy: str = "decompose_then_execute"
    output_contract: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class AgentSpec:
    id: str
    template: str
    goal_slice: str
    toolset: list[str] = field(default_factory=list)
    model_profile: str = "default"
    autonomy_mode: str = "autonomous"
    handoff_targets: list[str] = field(default_factory=list)
    budget: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class PolicySpec:
    max_iterations: int = 10
    max_parallelism: int = 4
    max_cost: float = 100.0
    approval_required_for: list[str] = field(default_factory=list)
    forbidden_tools: list[str] = field(default_factory=list)


@dataclass(slots=True)
class MemorySpec:
    shared_enabled: bool = True
    vector_enabled: bool = False
    retention_policy: str = "session"


@dataclass(slots=True)
class WorkflowSpec:
    id: str
    name: str
    strategy: str
    steps: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class PackageMetadata:
    name: str
    version: str
    description: str


@dataclass(slots=True)
class AgentSystemSpec:
    spec_version: str
    package: PackageMetadata
    llm_default: LLMProfile
    llm_profiles: dict[str, LLMProfile]
    goal: GoalSpec
    tools: list[ToolSpec]
    templates: list[AgentTemplate]
    agents: list[AgentSpec]
    workflows: list[WorkflowSpec]
    policies: PolicySpec = field(default_factory=PolicySpec)
    memory: MemorySpec = field(default_factory=MemorySpec)
    observability: dict[str, Any] = field(default_factory=dict)
    deployment: dict[str, Any] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_version": self.spec_version,
            "package": asdict(self.package),
            "llm": {
                "default_provider": asdict(self.llm_default),
                "profiles": {key: asdict(value) for key, value in self.llm_profiles.items()},
            },
            "goal": asdict(self.goal),
            "tools": [asdict(tool) for tool in self.tools],
            "templates": [asdict(template) for template in self.templates],
            "agents": [asdict(agent) for agent in self.agents],
            "workflows": [asdict(workflow) for workflow in self.workflows],
            "policies": asdict(self.policies),
            "memory": asdict(self.memory),
            "observability": self.observability,
            "deployment": self.deployment,
        }


@dataclass(slots=True)
class AtomicTask:
    id: str
    title: str
    description: str
    required_capabilities: list[str]
    required_tools: list[str]
    depends_on: list[str] = field(default_factory=list)
    parallelizable: bool = False
    verification: str = ""


@dataclass(slots=True)
class ExecutionBatch:
    id: str
    task_ids: list[str]


@dataclass(slots=True)
class OrchestrationPlan:
    workflow_id: str
    topology: str
    tasks: list[AtomicTask]
    batches: list[ExecutionBatch]
    pseudocode: list[str]


@dataclass(slots=True)
class CompiledProject:
    spec: AgentSystemSpec
    inferred_capabilities: list[str]
    task_graph: list[AtomicTask]
    orchestration: OrchestrationPlan
    warnings: list[str] = field(default_factory=list)

    def write_json(self, path: str | Path) -> None:
        payload = {
            "spec": self.spec.to_dict(),
            "inferred_capabilities": self.inferred_capabilities,
            "task_graph": [asdict(task) for task in self.task_graph],
            "orchestration": {
                "workflow_id": self.orchestration.workflow_id,
                "topology": self.orchestration.topology,
                "tasks": [asdict(task) for task in self.orchestration.tasks],
                "batches": [asdict(batch) for batch in self.orchestration.batches],
                "pseudocode": self.orchestration.pseudocode,
            },
            "warnings": self.warnings,
        }
        Path(path).write_text(json.dumps(payload, indent=2), encoding="utf-8")
