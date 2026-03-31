from __future__ import annotations

from pathlib import Path

from .loader import SpecLoader
from .orchestrator import OrchestrationCompiler
from .package_generator import PackageGenerator
from .planner import CapabilityInferer, TaskDecomposer
from .runtime import InMemoryRuntime, RunResult
from .validator import SpecValidator
from .models import AgentSystemSpec, CompiledProject


class AgentForgeService:
    def __init__(self) -> None:
        self.package_generator = PackageGenerator()
        self.runtime = InMemoryRuntime()

    def load(self, path: str | Path) -> AgentSystemSpec:
        return SpecLoader.load_file(path)

    def compile(self, spec: AgentSystemSpec) -> CompiledProject:
        warnings = SpecValidator.validate(spec)
        capabilities = CapabilityInferer.infer(spec)
        task_graph = TaskDecomposer.decompose(spec, capabilities)
        orchestration = OrchestrationCompiler.compile(spec, task_graph)
        return CompiledProject(
            spec=spec,
            inferred_capabilities=capabilities,
            task_graph=task_graph,
            orchestration=orchestration,
            warnings=warnings,
        )

    def generate_package(self, project: CompiledProject, output_dir: str | Path) -> Path:
        return self.package_generator.generate(project, output_dir)

    def run(self, project: CompiledProject, run_id: str = "run-local") -> RunResult:
        return self.runtime.execute(project, run_id=run_id)
