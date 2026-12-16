
from typing import TypedDict, Literal, NotRequired, Annotated
from operator import add

from langgraph.graph import MessagesState


class TaskStep(TypedDict):
    id: int
    description: str
    depends_on: list[int]
    specialist: str
    parallelizable: bool
    status: Literal[
        "pending",
        "in_progress",
        "completed",
        "skipped",
        "failed",
    ]
    result: str


class TaskPlan(TypedDict):
    objective: str
    steps: list[TaskStep]


class NexusState(MessagesState):

    task_id: NotRequired[str]
    objective: NotRequired[str]
    plan: NotRequired[TaskPlan | None]

    current_step: NotRequired[int]
    step_attempts: NotRequired[int]
    recovery_attempts: NotRequired[int]
    step: NotRequired[TaskStep]
    step_decision: NotRequired[str]
    task_complete: NotRequired[bool]

    task_status: NotRequired[
        Literal[
            "pending",
            "in_progress",
            "completed",
            "recovering",
            "failed",
        ]
    ]

    selected_specialist: NotRequired[str]
    specialist_task: NotRequired[str]
    specialist_result: NotRequired[str]

    task_results: NotRequired[list[dict]]
    specialist_context: NotRequired[str]

    # IDs of the steps in the currently dispatched batch.
    parallel_batch: NotRequired[list[int]]

    # Concurrent workers append their individual results.
    parallel_results: Annotated[list[dict], add]
    retrieved_memories: NotRequired[list[dict]]
