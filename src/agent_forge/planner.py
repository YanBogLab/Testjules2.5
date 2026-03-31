from __future__ import annotations

from collections import defaultdict
import re

from .models import AgentSystemSpec, AtomicTask


class CapabilityInferer:
    KEYWORDS = {
        "research": ["research", "analyze", "discover", "investigate"],
        "retrieval": ["find", "lookup", "retrieve", "search"],
        "coding": ["build", "implement", "code", "develop", "generate"],
        "review": ["review", "validate", "check", "verify"],
        "communication": ["respond", "message", "notify", "report"],
        "planning": ["plan", "orchestrate", "coordinate", "decompose"],
    }

    @classmethod
    def infer(cls, spec: AgentSystemSpec) -> list[str]:
        mission = spec.goal.mission.lower()
        capabilities = {"planning"}
        for capability, words in cls.KEYWORDS.items():
            if any(word in mission for word in words):
                capabilities.add(capability)
        for tool in spec.tools:
            if tool.type in {"vector_db", "search", "files"}:
                capabilities.add("retrieval")
            if tool.type in {"api", "rest_api", "mcp", "db", "sql"}:
                capabilities.add("integration")
        return sorted(capabilities)


class TaskDecomposer:
    """Break complex goals into a simple dependency-aware task list."""

    @staticmethod
    def decompose(spec: AgentSystemSpec, capabilities: list[str]) -> list[AtomicTask]:
        task_titles = TaskDecomposer._sentence_splits(spec.goal.mission)
        tasks: list[AtomicTask] = []

        tasks.append(
            AtomicTask(
                id="T1",
                title="Normalize goal",
                description="Extract objectives, constraints, and success criteria from the mission.",
                required_capabilities=["planning"],
                required_tools=[],
                verification="Structured goal summary produced.",
            )
        )

        tool_ids = [tool.id for tool in spec.tools]
        if tool_ids:
            tasks.append(
                AtomicTask(
                    id="T2",
                    title="Probe available tools",
                    description="Map tools to required capabilities and detect gaps.",
                    required_capabilities=["planning", "integration"],
                    required_tools=tool_ids,
                    depends_on=["T1"],
                    parallelizable=False,
                    verification="Capability-to-tool map produced.",
                )
            )
        prior = "T2" if tool_ids else "T1"
        for index, title in enumerate(task_titles, start=3):
            tasks.append(
                AtomicTask(
                    id=f"T{index}",
                    title=title[:60],
                    description=f"Execute sub-goal: {title}",
                    required_capabilities=TaskDecomposer._capabilities_for_text(title, capabilities),
                    required_tools=TaskDecomposer._tools_for_text(title, spec),
                    depends_on=[prior],
                    parallelizable=True,
                    verification=f"Sub-goal '{title}' completed and verified.",
                )
            )
            prior = f"T{index}"
        tasks.append(
            AtomicTask(
                id=f"T{len(tasks)+1}",
                title="Review and finalize",
                description="Validate outputs against success criteria and produce final package/run result.",
                required_capabilities=["review"],
                required_tools=[],
                depends_on=[prior],
                verification="Final output validated against success criteria.",
            )
        )
        return tasks

    @staticmethod
    def _sentence_splits(text: str) -> list[str]:
        candidates = [part.strip() for part in re.split(r"[.;]\s+|\band\b|\bthen\b", text) if part.strip()]
        return candidates[:6] if candidates else [text]

    @staticmethod
    def _capabilities_for_text(text: str, available: list[str]) -> list[str]:
        text_lower = text.lower()
        selected = [cap for cap in available if cap in text_lower]
        if "build" in text_lower or "generate" in text_lower:
            selected.append("coding")
        if "review" in text_lower or "validate" in text_lower:
            selected.append("review")
        if not selected:
            selected.append("planning")
        return sorted(set(selected))

    @staticmethod
    def _tools_for_text(text: str, spec: AgentSystemSpec) -> list[str]:
        text_lower = text.lower()
        selected: list[str] = []
        for tool in spec.tools:
            if tool.id.lower() in text_lower or tool.type.lower() in text_lower:
                selected.append(tool.id)
        return selected
