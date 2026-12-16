
from langchain_core.messages import AIMessage
from app.core.memory_manager import format_memory_context


async def execute_parallel_worker(state, specialists):
    step = state["step"]
    selected = step["specialist"]

    specialist = specialists.get(selected)

    if specialist is None:
        return {
            "parallel_results": [{
                "step_id": step["id"],
                "specialist": selected,
                "status": "failed",
                "findings": f"Specialist '{selected}' is not registered.",
                "tool_evidence": [],
            }]
        }

    print(
        f"\n[NEXUS PARALLEL] Starting step "
        f"{step['id']} with {selected.upper()}"
    )

    memory_context = format_memory_context(
        state.get("retrieved_memories", [])
    )

    task = f"""
READ-ONLY INVESTIGATION.

Do not perform mutations, deployments, scaling,
file modifications or other write operations.

RELEVANT HISTORICAL MEMORY:
{memory_context}

Historical memory may be outdated.
Verify current operational state using tools.

Task:
{step['description']}

Investigate using available tools.
Return clear findings supported by tool evidence.
"""

    try:
        result = await specialist.ainvoke({
            "task": task,
            "messages": [],
        })

        messages = result.get("messages", [])

        findings = []
        tool_evidence = []

        for message in messages:
            content = getattr(message, "content", "")

            if getattr(message, "tool_calls", None):
                for tool_call in message.tool_calls:
                    tool_evidence.append({
                        "type": "tool_call",
                        "name": tool_call.get("name"),
                        "arguments": tool_call.get("args", {}),
                    })

            if message.__class__.__name__ == "ToolMessage":
                tool_evidence.append({
                    "type": "tool_output",
                    "tool": getattr(message, "name", None),
                    "output": content,
                })

            if content:
                findings.append(str(content))

        findings = "\n".join(findings).strip()

        # Fallback for specialists that return structured findings.
        if not findings:
            findings = str(
                result.get("findings")
                or result.get("specialist_result")
                or ""
            ).strip()

        if not findings:
            raise RuntimeError(
                "Specialist returned no findings."
            )

        worker_result = {
            "step_id": step["id"],
            "specialist": selected,
            "task": step["description"],
            "status": "completed",
            "findings": findings,
            "tool_evidence": tool_evidence,
        }

    except Exception as exc:
        worker_result = {
            "step_id": step["id"],
            "specialist": selected,
            "task": step["description"],
            "status": "failed",
            "findings": "",
            "tool_evidence": [],
            "error": str(exc),
        }

        print(
            f"\n[NEXUS PARALLEL] Step {step['id']} failed: {exc}"
        )

    print(
        f"\n[NEXUS PARALLEL] Finished step {step['id']} "
        f"with status: {worker_result['status']}"
    )

    return {
        "parallel_results": [worker_result]
    }
