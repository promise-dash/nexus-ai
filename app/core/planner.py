
from typing import Literal

from pydantic import BaseModel, Field


class PlannedStep(BaseModel):
    id: int = Field(description="Unique sequential step ID")

    description: str = Field(
        description="Specific actionable engineering task"
    )

    depends_on: list[int] = Field(
        default_factory=list,
        description="IDs of prerequisite steps"
    )

    specialist: Literal[
        "docker",
        "kubernetes",
        "general",
    ] = Field(
        description="Specialist responsible for this task"
    )

    parallelizable: bool = Field(
        default=False,
        description=(
            "True only for independent, read-only "
            "Docker or Kubernetes investigations"
        )
    )

    status: Literal[
        "pending",
        "in_progress",
        "completed",
        "skipped",
        "failed",
    ] = "pending"

    result: str = ""


class ExecutionPlan(BaseModel):
    objective: str
    steps: list[PlannedStep]


def create_plan(model,objective: str,memory_context: str = "") -> ExecutionPlan:

    planner = model.with_structured_output(ExecutionPlan)

    return planner.invoke([
        {
            "role": "system",
            "content": """
You are Nexus's planning engine.

Create an actionable dependency-aware engineering plan.

Available specialists:
- docker: Docker containers and images.
- kubernetes: Kubernetes clusters, pods and deployments.
- general: Coding, analysis, CI/CD, infrastructure and other work.

Rules:
1. Assign unique sequential step IDs.
2. Use depends_on to identify prerequisites.
3. Use [] when a step has no prerequisites.
4. Never create circular dependencies.
5. A step can execute only after all its prerequisites complete.
6. Mark parallelizable=true only for independent,
   read-only investigations.
7. Only Docker and Kubernetes investigations may be
   parallelizable in this version.
8. General-agent tasks must have parallelizable=false.
9. Mutations such as applying manifests, scaling,
   file modifications and deployments must be sequential.
10. Include verification after consequential operations.
11. Keep plans concise and actionable.
12. Do not execute tools.

INVESTIGATION PLANNING RULES:

1. For a request to investigate Docker and Kubernetes health,
   create one Docker investigation and one Kubernetes investigation.

2. These investigations should be parallelizable when independent.

3. Do not create separate verification steps merely to repeat
   an investigation already performed by a specialist.

4. Do not create separate report-writing steps for each specialist.
   The final general-agent step should combine their findings.

5. The final synthesis step must depend on all investigation steps.

6. Verification steps are appropriate only when they perform
   a distinct check that has not already been performed.

7. Never add steps just to make a plan appear more comprehensive.

CONDITIONAL EXECUTION RULES:

1. A step may be conditional on the result of an earlier step.

2. Express conditional requirements explicitly in the description.

3. If a condition is false, the dependent step must be marked skipped,
   not failed.

4. A skipped step is a valid terminal outcome.

5. Steps that depend on a skipped step may proceed if their
   required condition has been satisfied.

6. Verification steps must distinguish between:
   - An operation that was executed and needs verification.
   - An operation that was skipped because it was unnecessary.

7. Do not create a verification step for an operation that
   was never performed.

Return the complete structured execution plan.
"""
        },
        {
        "role": "user",
        "content": f"""
            USER OBJECTIVE:
            {objective}

            RELEVANT HISTORICAL ENGINEERING MEMORY:
            {memory_context or "No relevant historical memories."}

            Use historical memory as supporting context only.
            It may be outdated or incomplete.
            Do not assume historical operational state is still current.
            Verify dynamic facts using tools during execution.

            Create the execution plan.
        """
        }
    ])



def validate_plan(plan: ExecutionPlan):

    steps = {step.id: step for step in plan.steps}

    if not steps:
        raise ValueError("Planner returned an empty execution plan.")

    if len(steps) != len(plan.steps):
        raise ValueError("Planner returned duplicate step IDs.")

    for step in plan.steps:

        for dependency in step.depends_on:

            if dependency not in steps:
                raise ValueError(
                    f"Step {step.id} depends on missing step {dependency}."
                )

            if dependency == step.id:
                raise ValueError(
                    f"Step {step.id} cannot depend on itself."
                )

        if step.parallelizable:

            if step.specialist not in {"docker", "kubernetes"}:
                raise ValueError(
                    f"Step {step.id} uses an unsupported parallel specialist."
                )

    # Detect cycles using depth-first traversal.
    visiting = set()
    visited = set()

    def visit(step_id):

        if step_id in visiting:
            raise ValueError("Circular dependency detected.")

        if step_id in visited:
            return

        visiting.add(step_id)

        for dependency in steps[step_id].depends_on:
            visit(dependency)

        visiting.remove(step_id)
        visited.add(step_id)

    for step_id in steps:
        visit(step_id)

    return plan
