# Nexus AI — Local Engineering Agent

Nexus AI is an autonomous AI engineering agent designed to investigate and assist with Docker and Kubernetes workflows.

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
- Installable command-line interface (CLI)

## Prerequisites

Before installing Nexus, ensure you have:

- Python 3.11 or later
- An OpenAI API key with API access and billing enabled
- Docker Desktop or Docker Engine (for Docker operations)
- Kubernetes cluster access (for Kubernetes operations)
- `kubectl` configured (for Kubernetes operations)

Docker and Kubernetes are optional if you only intend to use the capabilities that don't require them.

## Installation

### Option 1: Install from GitHub source

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd nexus-ai
```

Create a virtual environment.

**Windows:**

```powershell
python -m venv .venv
.venv\Scripts\activate
```

**Linux/macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install Nexus:

```bash
python -m pip install --upgrade pip
pip install .
```

### Option 2: Install using the wheel

Download the latest `.whl` file from the Nexus GitHub Releases page.

Activate a Python virtual environment, then install:

```bash
pip install nexus_ai_agent-0.1.0-py3-none-any.whl
```

Use the actual wheel filename downloaded from the release.

## Configuration

Nexus requires an OpenAI API key.

Create a `.env` file in the directory from which you intend to launch Nexus:

```dotenv
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4o-mini
```

Replace the placeholder with your own API key.

Never share or commit your `.env` file.

### Optional database configuration

Nexus uses SQLite for task checkpoints and long-term engineering memory.

You can customize the data directory:

```dotenv
NEXUS_DATA_DIR=
NEXUS_CHECKPOINT_DB=
NEXUS_MEMORY_DB=
```

Leave these variables empty to use the default application-data directory.

## Run Nexus

Once installation and configuration are complete:

```bash
nexus
```

Alternatively, when running from the source repository:

```bash
python -m app.main
```

## Example interaction

```text
Nexus AI — Local Engineering Agent

You > Investigate the health of my Docker containers.

[NEXUS PLANNER] Creating execution plan...

[NEXUS] Registered specialists:
['docker', 'kubernetes']

[NEXUS EXECUTION] Starting investigation...

Nexus > Here are your container findings...
```

## Available capabilities

### 1. Task planning

Nexus converts natural-language engineering objectives into structured execution plans.

### 2. Specialist agents

Dedicated Docker and Kubernetes specialists investigate infrastructure tasks.

### 3. Parallel execution

Independent investigation tasks can execute concurrently.

### 4. MCP integration

Nexus discovers and uses tools through the Model Context Protocol.

### 5. Human-in-the-loop

Risky operations can require explicit human approval before execution.

### 6. Guardrails

Tool permissions distinguish allowed, approval-required and blocked operations.

### 7. Persistent execution

SQLite checkpoints allow tasks to be resumed.

To resume a task:

```text
resume YOUR_TASK_ID
```

### 8. Long-term memory

Nexus stores reusable engineering knowledge and retrieves relevant memories for future tasks.

## Evaluation

Run the evaluation suite:

```bash
python -m app.evals.run_evaluation
```

The report is generated at:

```text
evaluation_reports/latest_report.json
```

The current evaluation suite checks selected planning and policy behaviors. It is not an exhaustive production reliability benchmark.

## Persistence

Nexus maintains local SQLite databases for:

- Task checkpoints
- Long-term engineering memory

The default database location follows the operating system's application-data conventions.

## Security

Nexus includes:

- Tool permission boundaries
- Read-only and write-operation distinctions
- Approval-required operations
- Blocked operations
- Human-in-the-loop execution

Users should review their tool configuration and permissions before connecting Nexus to production infrastructure.

## Troubleshooting

**Nexus command not found**

Ensure the virtual environment where Nexus was installed is activated.

**OpenAI API key missing**

Verify that your `.env` file is present in the launch directory and contains a valid `OPENAI_API_KEY`.

**Docker operations fail**

Verify Docker is installed, running and accessible to your user account.

**Kubernetes operations fail**

Verify your cluster access and `kubectl` configuration:

```bash
kubectl get nodes
```

**Nexus cannot find its MCP server**

Ensure the installed package includes the bundled MCP server module. If installing from a wheel, download a complete release artifact rather than running directly from an incomplete source copy.

## Project Status

**Nexus AI — MVP 1**

Local-first AI engineering agent distributed as a Python CLI.

## Technology Stack

- Python
- LangChain
- LangGraph
- Model Context Protocol (MCP)
- OpenAI API
- SQLite
- Docker
- Kubernetes

## Limitations

- Requires an OpenAI API key.
- Docker and Kubernetes capabilities depend on local infrastructure access.
- LLM planning and responses may vary.
- Evaluation coverage is limited to selected planning and policy behaviors.
- Nexus MVP 1 is a local CLI application, not a hosted multi-user service.

## License

MIT
