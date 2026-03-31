from __future__ import annotations

from pathlib import Path
import json
import tempfile
import unittest

from agent_forge.loader import SpecLoader
from agent_forge.service import AgentForgeService


EXAMPLE_SPEC = Path("examples/customer-support-spec.json")


class AgentForgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.service = AgentForgeService()
        self.spec = SpecLoader.load_file(EXAMPLE_SPEC)

    def test_load_spec(self) -> None:
        self.assertEqual(self.spec.package.name, "customer-support-swarm")
        self.assertEqual(len(self.spec.tools), 3)

    def test_compile_project(self) -> None:
        project = self.service.compile(self.spec)
        self.assertIn("planning", project.inferred_capabilities)
        self.assertGreaterEqual(len(project.task_graph), 4)
        self.assertGreaterEqual(len(project.orchestration.batches), 1)

    def test_generate_package(self) -> None:
        project = self.service.compile(self.spec)
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_path = self.service.generate_package(project, tmp_dir)
            self.assertTrue((output_path / "manifest.json").exists())
            manifest = json.loads((output_path / "manifest.json").read_text())
            self.assertEqual(manifest["name"], "customer-support-swarm")

    def test_run_project(self) -> None:
        project = self.service.compile(self.spec)
        result = self.service.run(project, run_id="test-run")
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.run_id, "test-run")
        self.assertEqual(len(result.completed_tasks), len(project.task_graph))


if __name__ == "__main__":
    unittest.main()
