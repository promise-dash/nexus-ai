
from langchain_core.messages import AIMessage
from app.core.memory_manager import format_memory_context


async def execute_selected_specialist(state, specialists):

    # 1. Identify the selected specialist
    selected = state.get("selected_specialist")

    specialist = specialists.get(selected)

    if specialist is None:
        raise ValueError(
            f"Specialist not registered: {selected}"
        )

    # 2. Extract the current planned step
    plan = state.get("plan")

    if plan is None:
        raise ValueError("No execution plan found.")

    steps = plan["steps"]
    index = state.get("current_step", 0)

    if index >= len(steps):
        raise ValueError("No active task step.")

    current_step = steps[index]
    task = current_step["description"]

    # 3. Retrieve previous execution findings
    task_results = state.get("task_results", [])

    previous_context = state.get(
        "specialist_context", ""
    )

    memories = state.get("retrieved_memories", [])

    memory_context = format_memory_context(memories)

    # 4. Build the specialist's task with shared context
    specialist_task = f"""
        CURRENT TASK:
        {state.get("specialist_task") or task}

        PREVIOUS EXECUTION FINDINGS:
        {previous_context if previous_context else "No previous findings."}

        RELEVANT HISTORICAL ENGINEERING MEMORY:
        {memory_context}

        Use the previous findings where relevant.
        Verify important details using your own tools.
        Do not assume previous findings are necessarily complete.
"""

    # 5. Execute the specialist subgraph
    result = await specialist.ainvoke({
        "task": specialist_task,
        "messages": [],
    })

    # 6. Extract specialist findings
    messages = result.get("messages", [])

    findings = (
        messages[-1].content
        if messages
        else "Specialist returned no findings."
    )

    if not isinstance(findings, str):
        findings = str(findings)

    # 7. Record this execution
    step_result = {
        "step": index + 1,
        "specialist": selected,
        "task": task,
        "findings": findings,
    }

    updated_results = task_results + [step_result]

    # 8. Update accumulated context
    updated_context = previous_context + (
        f"\n\nStep {index + 1} - {selected.upper()}:\n"
        f"Task: {task}\n"
        f"Findings: {findings}"
    )

    # 9. Return updates to the parent graph
    return {
        "specialist_task": task,
        "specialist_result": findings,
        "task_results": updated_results,
        "specialist_context": updated_context,
        "messages": [
            AIMessage(
                content=(
                    f"{selected.upper()} SPECIALIST FINDINGS:\n"
                    f"{findings}"
                )
            )
        ],
    }
