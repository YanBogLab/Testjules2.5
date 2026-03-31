from __future__ import annotations

from collections import defaultdict

from .models import AgentSystemSpec, AtomicTask, ExecutionBatch, OrchestrationPlan


class OrchestrationCompiler:
    @staticmethod
    def compile(spec: AgentSystemSpec, tasks: list[AtomicTask]) -> OrchestrationPlan:
        workflow_id = spec.workflows[0].id if spec.workflows else "primary"
        topology = spec.workflows[0].strategy if spec.workflows else OrchestrationCompiler._infer_topology(spec)
        batches = OrchestrationCompiler._build_batches(tasks, spec.policies.max_parallelism)
        pseudocode = [
            "initialize runtime and load package manifest",
            "validate policies, budgets, secrets, and tool bindings",
            "hydrate shared memory and checkpoints",
            "select ready tasks from dependency graph",
            "execute independent tasks in parallel batches when safe",
            "score outputs, retry failures, and replan when conditions change",
            "run reviewer loop before final aggregation",
            "emit final result with structured audit events",
        ]
        return OrchestrationPlan(
            workflow_id=workflow_id,
            topology=topology,
            tasks=tasks,
            batches=batches,
            pseudocode=pseudocode,
        )

    @staticmethod
    def _infer_topology(spec: AgentSystemSpec) -> str:
        if len(spec.agents) <= 1:
            return "single-agent"
        if any(template.role == "reviewer" for template in spec.templates):
            return "planner-executor-reviewer"
        return "supervisor-worker"

    @staticmethod
    def _build_batches(tasks: list[AtomicTask], max_parallelism: int) -> list[ExecutionBatch]:
        dependency_counts = {task.id: len(task.depends_on) for task in tasks}
        dependents: dict[str, list[str]] = defaultdict(list)
        task_map = {task.id: task for task in tasks}
        for task in tasks:
            for dependency in task.depends_on:
                dependents[dependency].append(task.id)

        ready = [task.id for task in tasks if dependency_counts[task.id] == 0]
        batches: list[ExecutionBatch] = []
        seen: set[str] = set()
        batch_index = 1
        while ready:
            current: list[str] = []
            next_ready: list[str] = []
            for task_id in list(ready):
                if task_id in seen:
                    continue
                task = task_map[task_id]
                if current and (not task.parallelizable or len(current) >= max_parallelism):
                    next_ready.append(task_id)
                    continue
                current.append(task_id)
                seen.add(task_id)
            if current:
                batches.append(ExecutionBatch(id=f"B{batch_index}", task_ids=current))
                batch_index += 1
                for completed in current:
                    for dependent in dependents[completed]:
                        dependency_counts[dependent] -= 1
                        if dependency_counts[dependent] == 0:
                            next_ready.append(dependent)
            ready = next_ready
        return batches
