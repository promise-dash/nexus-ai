# Nexus AI — Local Engineering Agent

Nexus AI is an autonomous engineering agent designed to
investigate and assist with Docker and Kubernetes workflows.

Built using Python, LangChain, LangGraph and MCP.

## Features

- Multi-step task planning
- Docker and Kubernetes specialist agents
- Parallel specialist execution
- MCP tool integration
- Human-in-the-loop approval
- Read/write tool permission policies
- Persistent task checkpoints using SQLite
- Long-term engineering memory
- Guardrails and evaluation pipeline

## Architecture

User Objective
|
v
Nexus Planner
|
v
Task Dispatcher
|
+-------------------+
| |
v v
Docker Specialist Kubernetes Specialist
| |
+---------+---------+
|
v
Task Review
|
v
Recovery / Completion
|
v
Final Response

## Requirements

- Python 3.11+
- OpenAI API key
- Docker (for Docker operations)
- Kubernetes access (for Kubernetes operations)

## Installation

Clone the repository:

    git clone https://github.com/promise-dash/nexus-ai
    cd nexus-ai

Create a virtual environment:

    python -m venv .venv

Activate it on Windows:

    .venv\Scripts\activate

Activate it on Linux/macOS:

    source .venv/bin/activate

Install Nexus:

    python -m pip install -e .

Configure environment:

    copy .env.example .env

Add your OpenAI API key and model to .env.

## Run Nexus

    nexus

Alternative:

    python -m app.main

## Evaluation

Run the evaluation suite:

    python -m app.evals.run_evaluation

The report is generated in:

    evaluation_reports/latest_report.json

## Persistence

Nexus uses SQLite for:

- Task checkpoints
- Long-term engineering memory

The default database directory is managed by
the operating system's application-data conventions.

## Security

- Tool permission boundaries
- Approval-required operations
- Blocked operations
- Human-in-the-loop execution

## Project Status

Nexus MVP 1 — Local CLI release.

## Limitations

- Requires an OpenAI API key.
- Tool availability depends on local Docker and Kubernetes access.
- LLM planning and responses may vary.
- The evaluation suite covers selected planning and policy
  behaviors, not exhaustive production reliability.

## License

MIT
