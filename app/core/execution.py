from pydantic import BaseModel, Field
from typing import Literal


def prepare_step(state):

    plan = state["plan"]
    index = state.get("current_step", 0)

    if index >= len(plan["steps"]):
        return {
            "task_complete": True,
            "task_status": "completed",
        }

    steps = plan["steps"]
    step = steps[index]

    # Only proceed when all dependencies are resolved.
    dependency_ids = set(step.get("depends_on", []))

    dependency_results = [
        previous
        for previous in steps
        if (
            previous["id"] in dependency_ids
            and previous["status"] in {"completed", "skipped"}
        )
    ]

    if len(dependency_results) != len(dependency_ids):

        raise ValueError(
            f"Step {step['id']} has unresolved dependencies."
        )

    step["status"] = "in_progress"

    dependency_context = "\n\n".join(
        (
            f"Step {item['id']}: {item['description']}\n"
            f"Status: {item['status']}\n"
            f"Result: {item.get('result', '')}"
        )
        for item in dependency_results
    )

    specialist_task = (
        f"{step['description']}\n\n"
        f"PREVIOUS STEP RESULTS:\n{dependency_context}\n\n"
        "Use previous results when relevant. "
        "Do not repeat completed investigations unnecessarily. "
        "If this is a conditional action and its condition "
        "is false, explain that no action is required."
    )

    print(
        f"\n[NEXUS EXECUTION] "
        f"Step {index + 1}/{len(steps)}: "
        f"{step['description']}"
    )

    return {
        "plan": plan,
        "current_step": index,
        "step_attempts": state.get("step_attempts", 0),
        "specialist_task": specialist_task,
        "task_complete": False,
    }



class StepReview(BaseModel):
    decision: Literal["completed", "skipped", "failed"] = Field(
        description=(
            "Whether the step was completed, legitimately skipped, "
            "or failed."
        )
    )

    evidence: str = Field(
        description="Evidence supporting the decision."
    )



def review_step(state, llm):

    plan = state["plan"]
    index = state["current_step"]
    step = plan["steps"][index]

    # Gather evidence from prerequisite steps.
    dependency_ids = set(step.get("depends_on", []))

    dependency_results = [
        {
            "id": previous["id"],
            "description": previous["description"],
            "status": previous["status"],
            "result": previous.get("result", ""),
        }
        for previous in plan["steps"]
        if previous["id"] in dependency_ids
    ]

    reviewer = llm.with_structured_output(StepReview)

    review = reviewer.invoke([
        {
            "role": "system",
            "content": """
You are Nexus's execution reviewer.

Evaluate the current step using its execution history
and the results of its prerequisite steps.

Return exactly one decision:

1. completed
   The required work was successfully performed and supported
   by evidence.

2. skipped
   The step was conditional and its condition was evaluated.
   The condition was false, so performing the action was
   unnecessary.

3. failed
   Required work was attempted but could not be completed,
   or the available evidence is insufficient to establish
   a legitimate skip.

IMPORTANT CONDITIONAL EXECUTION RULES:

- "Scale if more replicas are needed" is a conditional action.
- If the dependency investigation shows that the deployment
  is healthy and additional replicas are not justified,
  mark the scaling step skipped.
- Do not mark a legitimate skip as failed.
- Do not claim an operation was performed if it was not.
- A skipped action does not require execution evidence for
  the action itself; it requires evidence that its condition
  was evaluated and was false.

INVESTIGATION RULES:

- Require actual tool output or execution evidence.
- Do not trust unsupported agent claims.

SYNTHESIS RULES:

- Use completed and skipped dependency results.
- Do not require new tool calls if existing evidence is sufficient.
- A synthesis step can complete using prior investigation results.

Be strict, but understand conditional execution.
"""
        },
        {
            "role": "user",
            "content": f"""
CURRENT STEP:
{step["description"]}

PREREQUISITE RESULTS:
{dependency_results}

EXECUTION HISTORY:
{state["messages"][-10:]}

Evaluate this step and return the appropriate decision.
"""
        }
    ])

    attempts = state.get("step_attempts", 0)

    if review.decision in {"completed", "skipped"}:

        step["status"] = review.decision
        step["result"] = review.evidence

        print(
            f"\n[NEXUS REVIEW] "
            f"Step {index + 1} {review.decision}."
        )
        print(f"Evidence: {review.evidence}")

        next_index = index + 1
        finished = next_index >= len(plan["steps"])

        return {
            "plan": plan,
            "current_step": next_index,
            "step_attempts": 0,
            "step_decision": "done" if finished else "next",
            "task_complete": finished,
            "task_status": (
                "completed" if finished else "in_progress"
            ),
        }

    if attempts < 1:

        print(
            f"\n[NEXUS REVIEW] "
            f"Step {index + 1} incomplete. Retrying."
        )

        return {
            "step_attempts": attempts + 1,
            "step_decision": "retry",
        }

    step["status"] = "failed"
    step["result"] = review.evidence

    print(f"\n[NEXUS REVIEW] Step {index + 1} failed.")
    print(f"Reason: {review.evidence}")

    return {
        "plan": plan,
        "step_decision": "stop",
        "task_complete": False,
        "task_status": "recovering",
    }
