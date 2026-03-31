from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import json

from .models import CompiledProject
from .utils import ensure_directory


class PackageGenerator:
    """Generate a deployable package structure from a compiled project."""

    def generate(self, project: CompiledProject, output_dir: str | Path) -> Path:
        root = ensure_directory(output_dir)
        for directory in [
            root / "prompts",
            root / "workflows",
            root / "tools" / "schemas",
            root / "tools" / "mocks",
            root / "memory",
            root / "policies",
            root / "observability",
            root / "tests" / "fixtures",
            root / "deployment",
            root / "src",
            root / "docs",
        ]:
            ensure_directory(directory)

        (root / "manifest.json").write_text(
            json.dumps(
                {
                    "name": project.spec.package.name,
                    "version": project.spec.package.version,
                    "description": project.spec.package.description,
                    "workflow": project.orchestration.workflow_id,
                    "topology": project.orchestration.topology,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        (root / "compiled-project.json").write_text(
            json.dumps(
                {
                    "inferred_capabilities": project.inferred_capabilities,
                    "task_graph": [asdict(task) for task in project.task_graph],
                    "batches": [asdict(batch) for batch in project.orchestration.batches],
                    "warnings": project.warnings,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        (root / "workflows" / f"{project.orchestration.workflow_id}.json").write_text(
            json.dumps(
                {
                    "workflow_id": project.orchestration.workflow_id,
                    "topology": project.orchestration.topology,
                    "pseudocode": project.orchestration.pseudocode,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        (root / "prompts" / "planner.system.txt").write_text(
            self._planner_prompt(project), encoding="utf-8"
        )
        (root / "docs" / "runbook.md").write_text(self._runbook(project), encoding="utf-8")
        (root / "deployment" / "env.example").write_text(
            "OPENAI_API_KEY=replace-me\nOPENAI_BASE_URL=https://api.openai.com/v1\nMODEL_NAME=gpt-4.1-mini\n",
            encoding="utf-8",
        )
        return root

    @staticmethod
    def _planner_prompt(project: CompiledProject) -> str:
        return (
            f"You are the planner for package '{project.spec.package.name}'.\n"
            f"Mission: {project.spec.goal.mission}\n"
            f"Success criteria: {', '.join(project.spec.goal.success_criteria) or 'none provided'}\n"
            f"Constraints: {', '.join(project.spec.goal.constraints) or 'none provided'}\n"
            "Always decompose work into verifiable tasks, respect policy limits, and prefer parallel execution only when dependencies and side effects allow it.\n"
        )

    @staticmethod
    def _runbook(project: CompiledProject) -> str:
        lines = [
            f"# Runbook for {project.spec.package.name}",
            "",
            "## Execution batches",
        ]
        for batch in project.orchestration.batches:
            lines.append(f"- {batch.id}: {', '.join(batch.task_ids)}")
        return "\n".join(lines) + "\n"
