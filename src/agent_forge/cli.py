from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .service import AgentForgeService


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent-forge", description="Generate and execute autonomous agent packages.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="Validate a spec file.")
    validate_parser.add_argument("spec")

    compile_parser = subparsers.add_parser("compile", help="Compile a spec file into a task graph.")
    compile_parser.add_argument("spec")
    compile_parser.add_argument("--output", default="compiled-project.json")

    generate_parser = subparsers.add_parser("generate", help="Generate a package directory.")
    generate_parser.add_argument("spec")
    generate_parser.add_argument("--output-dir", default="dist/package")

    run_parser = subparsers.add_parser("run", help="Compile and execute a spec file.")
    run_parser.add_argument("spec")
    run_parser.add_argument("--run-id", default="run-local")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    service = AgentForgeService()
    spec = service.load(args.spec)

    if args.command == "validate":
        project = service.compile(spec)
        print(json.dumps({"status": "ok", "warnings": project.warnings}, indent=2))
        return 0

    if args.command == "compile":
        project = service.compile(spec)
        project.write_json(args.output)
        print(f"Compiled project written to {args.output}")
        return 0

    if args.command == "generate":
        project = service.compile(spec)
        output = service.generate_package(project, args.output_dir)
        print(f"Package generated at {output}")
        return 0

    if args.command == "run":
        project = service.compile(spec)
        run_result = service.run(project, run_id=args.run_id)
        print(
            json.dumps(
                {
                    "run_id": run_result.run_id,
                    "status": run_result.status,
                    "completed_tasks": run_result.completed_tasks,
                },
                indent=2,
            )
        )
        return 0

    parser.print_help(sys.stderr)
    return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
