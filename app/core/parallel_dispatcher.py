
from langgraph.types import Send


def dispatch_parallel_node(state):

    plan = state["plan"]
    steps = plan["steps"]

    completed_ids = {
        step["id"]
        for step in steps
        if step["status"] in {"completed", "skipped"}
    }

    ready_parallel = [
        step
        for step in steps
        if (
            step["status"] == "pending"
            and step.get("parallelizable", False)
            and step.get("specialist") in {"docker", "kubernetes"}
            and set(step.get("depends_on", [])).issubset(completed_ids)
        )
    ]

    if ready_parallel:

        ready_ids = {step["id"] for step in ready_parallel}

        updated_steps = []

        for step in steps:
            updated = dict(step)

            if step["id"] in ready_ids:
                updated["status"] = "in_progress"

            updated_steps.append(updated)

        plan["steps"] = updated_steps

        return {
            "plan": plan,
            "parallel_batch": list(ready_ids),
        }

    # No parallel batch is ready. Find the next
    # dependency-ready sequential step.
    for index, step in enumerate(steps):

        if step["status"] != "pending":
            continue

        dependencies = set(step.get("depends_on", []))

        if dependencies.issubset(completed_ids):

            return {
                "current_step": index,
                "parallel_batch": [],
            }

    return {
        "parallel_batch": [],
    }


def route_after_dispatch(state):

    batch = state.get("parallel_batch", [])

    if batch:

        plan = state["plan"]
        steps_by_id = {
            step["id"]: step
            for step in plan["steps"]
        }

        return [
            Send(
                "parallel_worker",
                {
                    "step": steps_by_id[step_id],
                    "retrieved_memories": state.get(
                        "retrieved_memories", []
                    ),
                },
            )
            for step_id in batch
        ]

    steps = state["plan"]["steps"]

    if all(
        step["status"] in {"completed", "skipped"}
        for step in steps
    ):
        return "completed"

    if any(
        step["status"] == "failed"
        for step in steps
    ):
        return "failed"

    completed_ids = {
        step["id"]
        for step in steps
        if step["status"] in {"completed", "skipped"}
    }

    sequential_ready = any(
        step["status"] == "pending"
        and set(step.get("depends_on", [])).issubset(completed_ids)
        for step in steps
    )

    if sequential_ready:
        return "sequential"

    return "blocked"


def aggregate_parallel_results(state):

    plan = state["plan"]
    batch_ids = set(state.get("parallel_batch", []))

    batch_results = [
        result
        for result in state.get("parallel_results", [])
        if result["step_id"] in batch_ids
    ]

    result_by_id = {
        result["step_id"]: result
        for result in batch_results
    }

    updated_steps = []

    for step in plan["steps"]:

        updated = dict(step)
        result = result_by_id.get(step["id"])

        if result:
            updated["status"] = result["status"]
            updated["result"] = result.get("findings", "")

            if result.get("error"):
                updated["result"] += (
                    f"\nWorker error: {result['error']}"
                )

        updated_steps.append(updated)

    plan["steps"] = updated_steps

    # Copy before appending; don't mutate the existing state list.
    task_results = list(state.get("task_results", []))
    context = state.get("specialist_context", "")

    for result in batch_results:

        task_results.append(result)

        context += (
            f"\n\nStep {result['step_id']} "
            f"- {result['specialist'].upper()}:\n"
            f"{result['findings']}"
        )

    failed = any(
        result["status"] == "failed"
        for result in batch_results
    )

    return {
        "plan": plan,
        "task_results": task_results,
        "specialist_context": context,
        "task_status": "failed" if failed else "in_progress",
        "parallel_batch": [],
    }
