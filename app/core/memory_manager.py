
import re

from typing import Literal
from pydantic import BaseModel, Field

from app.core.memory_store import (
    initialize_memory_db,
    search_memories,
    save_memory,
)


class ExtractedMemory(BaseModel):

    content: str = Field(
        description="One concise, reusable engineering fact."
    )

    category: Literal[
        "project",
        "docker",
        "kubernetes",
        "infrastructure",
        "ci_cd",
        "architecture",
        "incident",
        "general",
    ]


class MemoryExtraction(BaseModel):

    memories: list[ExtractedMemory]


# Avoid storing credentials or obvious secret values.
SECRET_PATTERNS = [
    re.compile(
        r"(?i)(api[_-]?key|password|secret|token|"
        r"authorization)\s*[:=]\s*\S+"
    ),
    re.compile(
        r"\bsk-[A-Za-z0-9_-]{15,}\b"
    ),
    re.compile(
        r"-----BEGIN .*PRIVATE KEY-----"
    ),
]


def contains_sensitive_data(text):

    return any(
        pattern.search(text)
        for pattern in SECRET_PATTERNS
    )


def retrieve_task_memories(objective, limit=5):

    initialize_memory_db()

    memories = search_memories(
        objective,
        limit=limit,
    )

    # Keep retrieved context bounded.
    selected = []

    total_chars = 0
    max_chars = 3000

    for memory in memories:

        content = memory["content"]

        if total_chars + len(content) > max_chars:
            continue

        selected.append(memory)
        total_chars += len(content)

    return selected


def format_memory_context(memories):

    if not memories:
        return "No relevant historical memories were found."

    sections = []

    for memory in memories:

        sections.append(
            f"""
Memory ID: {memory['id']}
Category: {memory['category']}
Source task: {memory['source_task_id']}
Knowledge: {memory['content']}
"""
        )

    return "\n".join(sections)


def extract_and_save_memories(
    llm,
    objective,
    plan,
    task_id,
):

    if plan is None:
        return 0

    # Only use successfully completed steps.
    completed_steps = [
        {
            "description": step["description"],
            "result": step.get("result", ""),
        }
        for step in plan["steps"]
        if step["status"] == "completed"
    ]

    if not completed_steps:
        return 0

    extractor = llm.with_structured_output(
        MemoryExtraction
    )

    extraction = extractor.invoke([
        {
            "role": "system",
            "content": """
You extract durable engineering knowledge for Nexus.

Extract only information likely to remain useful
across future independent engineering tasks.

Good examples:
- The application is deployed in namespace nexus-demo.
- The backend service listens on port 8080.
- The project uses Argo CD for GitOps deployments.
- A documented architectural decision was made.

Do NOT store:
- Temporary pod or container status.
- Current CPU or memory usage.
- Current replica counts.
- Temporary deployment health.
- Secrets, tokens, credentials or private keys.
- Unsupported assumptions.
- Generic facts that any engineer already knows.
- Unverified claims.

Each memory must be concise, specific and reusable.

If nothing is worth remembering, return an empty list.
"""
        },
        {
            "role": "user",
            "content": f"""
TASK OBJECTIVE:
{objective}

SUCCESSFULLY COMPLETED EXECUTION STEPS:
{completed_steps}

Extract durable knowledge only.
"""
        },
    ])

    saved_count = 0

    for memory in extraction.memories:

        content = memory.content.strip()

        if not content:
            continue

        if contains_sensitive_data(content):
            continue

        # Avoid storing overly large records.
        if len(content) > 500:
            continue

        memory_id = save_memory(
            content=content,
            category=memory.category,
            source_task_id=task_id,
        )

        if memory_id is not None:
            saved_count += 1

    return saved_count
