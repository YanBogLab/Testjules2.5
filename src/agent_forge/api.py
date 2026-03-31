from __future__ import annotations

from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json

from .service import AgentForgeService


class AgentForgeRequestHandler(BaseHTTPRequestHandler):
    service = AgentForgeService()

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._send_json({"status": "ok"})
            return
        self._send_json({"error": "not_found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8") if length else "{}"
        payload = json.loads(body)

        if self.path == "/specs/validate":
            spec = self.service.load(payload["spec_path"])
            project = self.service.compile(spec)
            self._send_json({"status": "ok", "warnings": project.warnings})
            return

        if self.path == "/specs/compile":
            spec = self.service.load(payload["spec_path"])
            project = self.service.compile(spec)
            self._send_json(
                {
                    "package": project.spec.package.name,
                    "capabilities": project.inferred_capabilities,
                    "tasks": [asdict(task) for task in project.task_graph],
                }
            )
            return

        if self.path == "/packages/generate":
            spec = self.service.load(payload["spec_path"])
            project = self.service.compile(spec)
            output_dir = payload.get("output_dir", "dist/package")
            package_path = self.service.generate_package(project, output_dir)
            self._send_json({"status": "ok", "package_path": str(package_path)})
            return

        if self.path == "/runs":
            spec = self.service.load(payload["spec_path"])
            project = self.service.compile(spec)
            run_result = self.service.run(project, run_id=payload.get("run_id", "api-run"))
            self._send_json(
                {
                    "run_id": run_result.run_id,
                    "status": run_result.status,
                    "completed_tasks": run_result.completed_tasks,
                }
            )
            return

        self._send_json({"error": "not_found"}, status=HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args: object) -> None:  # pragma: no cover
        return

    def _send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def serve(host: str = "127.0.0.1", port: int = 8080) -> None:
    server = ThreadingHTTPServer((host, port), AgentForgeRequestHandler)
    print(f"Agent Forge API listening on http://{host}:{port}")
    server.serve_forever()
