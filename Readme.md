# Agent Forge

Agent Forge is a complete Python application for designing, compiling, packaging, and executing autonomous agents and coordinated agent swarms from a declarative specification.

## Features

- LLM-agnostic configuration via OpenAI-compatible `base_url`, `api_key`, and `model` settings.
- Typed specification model for goals, tools, templates, agents, workflows, policies, memory, and deployment.
- Capability inference and task decomposition for turning complex missions into verifiable subtasks.
- Orchestration compilation with dependency-aware execution batches and parallel-safe scheduling.
- Package generation that emits manifests, prompts, workflow artifacts, deployment stubs, and runbooks.
- Deterministic in-memory runtime for local execution, simulation, and testing.
- CLI commands plus a lightweight HTTP API.

## Project layout

- `src/agent_forge/`: core application source code.
- `examples/customer-support-spec.json`: runnable example spec.
- `tests/test_agent_forge.py`: unit tests for loading, compiling, generating, and running.
- `docs/autonomous-agent-specification-system.md`: high-level product and architecture specification.

## Quick start

### Validate a spec

```bash
PYTHONPATH=src python -m agent_forge validate examples/customer-support-spec.json
```

### Compile a project

```bash
PYTHONPATH=src python -m agent_forge compile examples/customer-support-spec.json --output compiled-project.json
```

### Generate a package

```bash
PYTHONPATH=src python -m agent_forge generate examples/customer-support-spec.json --output-dir dist/package
```

### Execute a run

```bash
PYTHONPATH=src python -m agent_forge run examples/customer-support-spec.json --run-id demo-run
```

## API

A small built-in HTTP server is provided in `agent_forge.api` with endpoints for:

- `POST /specs/validate`
- `POST /specs/compile`
- `POST /packages/generate`
- `POST /runs`
- `GET /health`

## Notes

- JSON specs work out of the box.
- YAML specs are supported when `PyYAML` is installed in the runtime environment.
- The runtime included here is intentionally deterministic and local-first so the project remains easy to test and extend.
