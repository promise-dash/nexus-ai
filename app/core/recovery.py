
from pydantic import BaseModel, Field


class RecoveryDecision(BaseModel):
    can_recover: bool = Field(
        description="Whether the failed step can be recovered"
    )

    revised_description: str = Field(
        description="A corrected, actionable replacement step"
    )

    reason: str = Field(
        description="Why the previous approach failed and how to recover"
    )


def recovery_node(state, llm):
    plan = state["plan"]
    index = state["current_step"]
    step = plan["steps"][index]

    recovery_count = state.get("recovery_attempts", 0)

    if recovery_count >= 1:
        return {
            "task_status": "failed",
            "task_complete": False,
            "step_decision": "abort",
        }

    recovery_model = llm.with_structured_output(
        RecoveryDecision
    )

    decision = recovery_model.invoke([
        {
            "role": "system",
            "content": """
You are Nexus's engineering recovery planner.

A task step has failed even after a retry.

Analyze the failure and propose a better approach.

Rules:
- Do not repeat the exact failed approach.
- Use the available tool capabilities.
- Prefer inspecting actual files before editing.
- Never assume an unavailable capability exists.
- Do not change already completed steps.
- If the task cannot safely be recovered, set can_recover to false.
- Make the replacement step specific and actionable.

IMPORTANT TOOL RESTRICTIONS:

Available filesystem tools:
- list_files
- read_file
- write_file
- edit_file

Available terminal commands are restricted by Nexus's
terminal allowlist.

Never suggest:
- ls
- dir
- arbitrary shell commands
- unsupported browser operations

For filesystem inspection, use list_files.
For file inspection, use read_file.

Only suggest actions that Nexus can actually execute.
If no supported approach exists, set can_recover to false.
"""
        },
        {
            "role": "user",
            "content": f"""
Overall objective:
{plan["objective"]}

Failed step:
{step["description"]}

Failure evidence:
{step["result"]}

Recent execution history:
{state["messages"][-10:]}
"""
        }
    ])

    if not decision.can_recover:
        print("\n[NEXUS RECOVERY] Unable to recover.")
        print(decision.reason)

        return {
            "task_status": "failed",
            "task_complete": False,
            "step_decision": "abort",
        }

    print("\n[NEXUS RECOVERY] Replanning failed step.")
    print(f"Reason: {decision.reason}")
    print(f"New approach: {decision.revised_description}")

    step["description"] = decision.revised_description
    step["status"] = "pending"
    step["result"] = f"Recovery context: {decision.reason}"

    return {
        "plan": plan,
        "current_step": index,
        "step_attempts": 1,
        "recovery_attempts": recovery_count + 1,
        "step_decision": "retry",
        "task_status": "in_progress",
    }
