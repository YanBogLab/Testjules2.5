from __future__ import annotations

from .exceptions import SpecError
from .models import AgentSystemSpec


class SpecValidator:
    """Validate semantic rules that go beyond schema shape."""

    @staticmethod
    def validate(spec: AgentSystemSpec) -> list[str]:
        warnings: list[str] = []
        if not spec.goal.mission.strip():
            raise SpecError("Goal mission must not be empty.")
        if not spec.templates:
            warnings.append("No templates were defined; generator will infer default templates.")
        tool_ids = {tool.id for tool in spec.tools}
        if len(tool_ids) != len(spec.tools):
            raise SpecError("Tool ids must be unique.")
        profile_ids = {"default", *spec.llm_profiles.keys()}
        for agent in spec.agents:
            if agent.model_profile not in profile_ids:
                raise SpecError(f"Agent '{agent.id}' references missing model profile '{agent.model_profile}'.")
            missing_tools = [tool for tool in agent.toolset if tool not in tool_ids]
            if missing_tools:
                raise SpecError(f"Agent '{agent.id}' references undefined tools: {missing_tools}")
        if spec.policies.max_parallelism < 1:
            raise SpecError("max_parallelism must be at least 1.")
        if spec.policies.max_iterations < 1:
            raise SpecError("max_iterations must be at least 1.")
        return warnings
