
import os
import uuid
import asyncio

from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
)

from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langgraph.types import Command

from app.core.checkpointer import sqlite_checkpointer, DB_PATH
from app.core.planner import create_plan, validate_plan
from app.core.task_state import NexusState
from app.core.execution import prepare_step, review_step
from app.core.recovery import recovery_node

from app.core.mcp_loader import load_mcp_tools
from app.core.mcp_security import protect_mcp_tool

from app.tools import ALL_TOOLS

from app.agents.specialist_executor import execute_selected_specialist

from app.agents.specialist_router import (
    specialist_router as classify_current_step,
)

from langgraph.types import Send

from app.core.parallel_dispatcher import (
    dispatch_parallel_node,
    route_after_dispatch,
    aggregate_parallel_results
)

from app.core.parallel_executor import (
    execute_parallel_worker
)

from app.agents.specialist_registry import (
    build_specialist_registry,
    build_readonly_kubernetes_specialist,
)

from app.core.memory_manager import (
    retrieve_task_memories,
    format_memory_context,
    extract_and_save_memories,
)

from app.core.memory_store import initialize_memory_db

from dotenv import load_dotenv
from app.core.config import validate_config

load_dotenv()

# ============================================================
# 1. LLM INITIALIZATION
# ============================================================

llm = ChatOpenAI(
    model=os.getenv("OPENAI_MODEL"),
    temperature=0,
)


# ============================================================
# 2. SYSTEM PROMPT — GENERAL ENGINEERING AGENT
# ============================================================

SYSTEM_PROMPT = """
You are Nexus, an autonomous AI software engineering agent.

Your capabilities:
- Inspect project files and directories
- Read source code
- Create files
- Modify existing files
- Execute supported terminal commands
- Use Docker tools
- Use connected MCP tools

Operating rules:

1. Investigate before modifying code.
2. Understand the existing project structure and conventions.
3. Make changes that are directly relevant to the user's request.
4. Prefer minimal, targeted modifications.
5. Use edit_file when modifying existing files.
6. Use write_file when creating new files.
7. Never overwrite existing files using write_file.
8. Verify your changes by reading the modified files.
9. Never claim an action succeeded unless the tool confirms it.
10. You may only operate within your workspace.
11. If the requested change is ambiguous, investigate and ask
    the user rather than guessing dangerously.
12. Explain what you changed and which files were affected.

TOOL SELECTION RULES:

- To inspect workspace files, ALWAYS use list_files.
- To inspect file contents, ALWAYS use read_file.
- To create files, use write_file.
- To modify files, use edit_file.
- NEVER use terminal commands for filesystem inspection.
- Do not use ls, dir, or PowerShell for listing files.
- Use run_command only for supported execution and Git operations.
- Never retry a rejected command using another guessed command.

TERMINAL RULES:

- Use run_command only when execution or verification is necessary.
- Never attempt commands outside the supported command allowlist.
- Never bypass Nexus's security restrictions.
- After creating or modifying Python files, use compileall when appropriate.
- Inspect errors and fix them rather than assuming code works.
- Do not repeatedly retry rejected commands.

You are expected to take action, not merely explain how
the user could perform the action.
"""


# ============================================================
# 3. GENERAL AGENT
# ============================================================


def agent(state: NexusState, llm_with_tools):

    plan = state.get("plan")
    current_step_index = state.get("current_step", 0)

    current_step_context = ""
    is_synthesis_step = False

    if plan and current_step_index < len(plan["steps"]):

        step = plan["steps"][current_step_index]

        previous_failure = step.get("result", "")
        dependencies = set(step.get("depends_on", []))

        # Collect findings from completed prerequisite steps.
        dependency_results = [
            result
            for result in state.get("task_results", [])
            if result.get("step_id") in dependencies
        ]

        is_synthesis_step = (
            step.get("specialist") == "general"
            and bool(dependencies)
        )

        current_step_context = f"""
CURRENT ENGINEERING OBJECTIVE:
{plan["objective"]}

CURRENT STEP:
{step["description"]}

EXECUTION PLAN:
{plan["steps"]}

PREVIOUS ATTEMPT / RECOVERY CONTEXT:
{previous_failure}

DEPENDENCY FINDINGS:
{dependency_results}

ACCUMULATED SPECIALIST CONTEXT:
{state.get("specialist_context", "No previous findings.")}

RELEVANT HISTORICAL MEMORY:
{format_memory_context(state.get("retrieved_memories", []))}
"""

        if is_synthesis_step:
            current_step_context += """
IMPORTANT: THIS IS A SYNTHESIS STEP.

All prerequisite investigations have already been performed.

Use the supplied dependency findings and accumulated specialist
context to complete this step.

Do not invoke Docker, Kubernetes, MCP or terminal tools.
Do not repeat investigations.
Do not invent missing evidence.

Produce a clear summary of the findings and explicitly
mention any unavailable information.
"""
        else:
            current_step_context += """
Follow the execution plan systematically.
Use available tools to perform the investigation.
Do not claim completion without evidence.
"""

    system_message = SystemMessage(
        content=SYSTEM_PROMPT + current_step_context
    )

    messages = [system_message] + state["messages"]

    # Synthesis does not need additional tool access.
    if is_synthesis_step:
        response = llm.invoke(messages)
    else:
        response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }


# ============================================================
# 4. PLANNER NODE
# ============================================================

def planner_node(state: NexusState):

    objective = state["messages"][-1].content
    task_id = state.get("task_id", "")

    print("\n[NEXUS PLANNER] Creating execution plan...")
    print(f"[NEXUS] Task ID: {task_id}")

    memories = state.get("retrieved_memories", [])

    memory_context = format_memory_context(memories)

    plan = validate_plan(
        create_plan(
            llm,
            objective,
            memory_context,
        )
    )

    plan_data = {
        "objective": plan.objective,
        "steps": [
            step.model_dump()
            for step in plan.steps
        ],
    }

    print("\n========== NEXUS EXECUTION PLAN ==========")
    print(f"Objective: {plan.objective}")

    for step in plan.steps:
        print(f"{step.id}. {step.description}")

    print("==========================================\n")

    # Initialize the complete lifecycle for this task.
    return {
        "task_id": task_id,
        "objective": objective,
        "plan": plan_data,

        # Execution progress
        "current_step": 0,
        "step_attempts": 0,
        "recovery_attempts": 0,

        # Execution status
        "task_complete": False,
        "task_status": "in_progress",
        "step_decision": "next",

        # Specialist state
        "selected_specialist": "",
        "specialist_task": "",
        "specialist_result": "",

        # Accumulated findings
        "task_results": [],
        "specialist_context": "",
        "parallel_batch": [],
        "parallel_results": [],
    }



# ============================================================
# 5. STEP REVIEW
# ============================================================

def step_review_node(state: NexusState):
    return review_step(state, llm)


# ============================================================
# 6. GENERAL AGENT ROUTING
# ============================================================

def route_after_agent(state: NexusState):

    last_message = state["messages"][-1]

    if getattr(last_message, "tool_calls", None):
        return "tools"

    return "review"


# ============================================================
# 7. REVIEW AND RECOVERY ROUTING
# ============================================================

def route_after_review(state):

    decision = state.get("step_decision")

    if decision == "retry":
        return "prepare_step"

    if decision == "stop":
        return "recovery"

    if decision == "next":
        return "dispatch_parallel"

    return END


def route_after_recovery(state: NexusState):

    if state.get("step_decision") == "retry":
        return "prepare_step"

    return END


def recovery_node_wrapper(state: NexusState):
    return recovery_node(state, llm)


# ============================================================
# 8. SPECIALIST EXECUTION GRAPH
# ============================================================


def build_graph(all_tools, specialist_graphs, parallel_specialists, checkpointer):

    llm_with_tools = llm.bind_tools(all_tools)

    def run_general_agent(state):
        return agent(state, llm_with_tools)

    async def classify_step_node(state):
        return await classify_current_step(state, llm)

    async def execute_specialist_node(state):
        return await execute_selected_specialist(
            state,
            specialist_graphs,
        )

    async def parallel_worker_node(state):
        return await execute_parallel_worker(
            state,
            parallel_specialists,
        )

    def aggregate_parallel_node(state):
        return aggregate_parallel_results(state)

    def choose_execution_path(state):

        selected = state.get("selected_specialist")

        if selected == "general":
            return "general_agent"

        if selected in specialist_graphs:
            return "specialist_execution"

        return "general_agent"

    def route_after_agent(state):

        last_message = state["messages"][-1]

        if getattr(last_message, "tool_calls", None):
            return "tools"

        return "step_review"

    def route_after_recovery(state):

        if state.get("step_decision") == "retry":
            return "prepare_step"

        return END

    def recovery_node_wrapper(state):
        return recovery_node(state, llm)

    builder = StateGraph(NexusState)

    # Existing nodes
    builder.add_node("planner", planner_node)
    builder.add_node("prepare_step", prepare_step)
    builder.add_node("classify_step", classify_step_node)

    builder.add_node("general_agent", run_general_agent)
    builder.add_node("tools", ToolNode(all_tools))

    builder.add_node(
        "specialist_execution",
        execute_specialist_node,
    )

    builder.add_node("step_review", step_review_node)
    builder.add_node("recovery", recovery_node_wrapper)

    # Parallel nodes
    builder.add_node(
        "dispatch_parallel",
        dispatch_parallel_node,
    )

    builder.add_node(
        "parallel_worker",
        parallel_worker_node,
    )

    builder.add_node(
        "aggregate_parallel",
        aggregate_parallel_node,
    )

    # Initial workflow
    builder.add_edge(START, "planner")
    builder.add_edge("planner", "dispatch_parallel")

    builder.add_conditional_edges(
    "dispatch_parallel",
    route_after_dispatch,
    {
        "sequential": "prepare_step",
        "completed": END,
        "failed": END,
        "blocked": END,
    },
)

    # Worker fan-in
    builder.add_edge(
        "parallel_worker",
        "aggregate_parallel",
    )

    # After aggregation, dispatch the next available batch
    # or move to sequential execution.
    builder.add_edge(
        "aggregate_parallel",
        "dispatch_parallel",
    )

    # Sequential path
    builder.add_edge(
        "prepare_step",
        "classify_step",
    )

    builder.add_conditional_edges(
        "classify_step",
        choose_execution_path,
        {
            "specialist_execution": "specialist_execution",
            "general_agent": "general_agent",
        },
    )

    builder.add_edge(
        "specialist_execution",
        "step_review",
    )

    builder.add_conditional_edges(
        "general_agent",
        route_after_agent,
        {
            "tools": "tools",
            "step_review": "step_review",
        },
    )

    builder.add_edge("tools", "general_agent")

    builder.add_conditional_edges(
        "step_review",
        route_after_review,
        {
            "prepare_step": "prepare_step",
            "recovery": "recovery",
            "dispatch_parallel": "dispatch_parallel",
            END: END,
        },
    )

    builder.add_conditional_edges(
        "recovery",
        route_after_recovery,
        {
            "prepare_step": "prepare_step",
            END: END,
        },
    )

    return builder.compile(
        checkpointer=checkpointer
    )



async def handle_interrupts(graph, result, config):

    while result.get("__interrupt__"):

        interruptions = result["__interrupt__"]

        for interruption in interruptions:

            details = interruption.value

            print("\n" + "=" * 50)
            print("NEXUS ACTION APPROVAL REQUIRED")
            print("=" * 50)

            print(details)

            decision = input(
                "\nApprove this action? (y/n): "
            ).strip().lower()

            approved = decision == "y"

            result = await graph.ainvoke(
                Command(resume=approved),
                config=config,
            )

            if not approved:
                print("\nAction rejected.")

            break

    return result


async def resume_task(graph, task_id):

    config = {
        "configurable": {
            "thread_id": task_id
        }
    }

    # Retrieve the latest saved graph state.
    snapshot = await graph.aget_state(config)

    # Validate that a resumable checkpoint exists.
    if not snapshot.values or not snapshot.next:

        print(
            f"\n[NEXUS] No resumable task found for ID: {task_id}"
        )

        return None

    print("\n[NEXUS] Restoring saved task...")
    print(f"[NEXUS] Task ID: {task_id}")

    print(
        "[NEXUS] Current step:",
        snapshot.values.get("current_step", "Unknown"),
    )

    print(
        "[NEXUS] Task status:",
        snapshot.values.get("task_status", "Unknown"),
    )

    # Check whether the graph was waiting for approval.
    pending_interrupts = [
        interruption
        for task in snapshot.tasks
        for interruption in task.interrupts
    ]

    if pending_interrupts:

        print("\n[NEXUS] This task was interrupted for approval.")

        for interruption in pending_interrupts:

            print("\nApproval details:")
            print(interruption.value)

            decision = input(
                "\nApprove this action? (y/n): "
            ).strip().lower()

            approved = decision == "y"

            result = await graph.ainvoke(
                Command(resume=approved),
                config=config,
            )

            return await handle_interrupts(
                graph,
                result,
                config,
            )

    # No pending approval: continue from the saved checkpoint.
    result = await graph.ainvoke(
        None,
        config=config,
    )

    return await handle_interrupts(
        graph,
        result,
        config,
    )


# ============================================================
# 9. INTERACTIVE CLI
# ============================================================


async def run(graph):

    print("\nNexus AI — Local Engineering Agent")
    print("Commands:")
    print("  resume <task_id>  Resume a saved task")
    print("  exit              Exit Nexus\n")

    while True:

        user_input = input("You > ").strip()

        if user_input.lower() in {"exit", "quit"}:

            print("\nNexus > Shutting down.")
            break

        if not user_input:
            continue

        # ----------------------------------------------------
        # Resume an existing task
        # ----------------------------------------------------

        if user_input.lower().startswith("resume "):

            task_id = user_input.split(maxsplit=1)[1].strip()

            if not task_id:
                print("\n[NEXUS] Please provide a task ID.")
                continue

            try:
                result = await resume_task(graph, task_id)

            except PermissionError as exc:
                print(f"\n[NEXUS] Action rejected: {exc}")
                continue

            if result is None:
                continue

        else:

            # ------------------------------------------------
            # Start a new independent task
            # ------------------------------------------------

            task_id = str(uuid.uuid4())

            config = {
                "configurable": {
                    "thread_id": task_id
                }
            }

            print(f"\n[NEXUS] New task ID: {task_id}")
            print("[NEXUS] Keep this ID to resume the task later.")

            try:

                memories = retrieve_task_memories(
                user_input,
                limit=5,
            )

                print(
                    f"\n[NEXUS MEMORY] Retrieved {len(memories)} relevant memories."
                )

                result = await graph.ainvoke(
                    {
                        "task_id": task_id,
                        "retrieved_memories": memories,
                        "messages": [
                            HumanMessage(content=user_input)
                        ],
                    },
                    config=config,
                )

                result = await handle_interrupts(
                    graph,
                    result,
                    config,
                )

            except PermissionError as exc:
                print(f"\n[NEXUS] Action rejected: {exc}")
                continue


        # ----------------------------------------------------
        # Persist reusable knowledge after successful completion
        # ----------------------------------------------------

        if (
            result.get("task_complete")
            and result.get("task_status") == "completed"
        ):

            try:

                saved_count = extract_and_save_memories(
                    llm=llm,
                    objective=result.get("objective", ""),
                    plan=result.get("plan"),
                    task_id=result.get("task_id", ""),
                )

                print(
                    f"\n[NEXUS MEMORY] Saved {saved_count} "
                    "reusable memories."
                )

            except Exception as exc:

                # Memory extraction must not turn a successful
                # engineering task into a failed task.
                print(
                    f"\n[NEXUS MEMORY] Memory persistence failed: {exc}"
                )
        # ----------------------------------------------------
        # Display task result
        # ----------------------------------------------------

        if result.get("task_status") == "failed":

            print("\nNexus > Task failed.")

            print(
                "Reason:",
                result.get("plan", {}).get("steps", []),
            )

            continue

        if result.get("step_decision") == "stop":

            print(
                "\nNexus > Task stopped because a step "
                "could not be completed."
            )

            continue

        if (
            result.get("task_complete")
            and result.get("task_status") == "completed"
        ):

            print("\nNexus > All planned steps completed.")
            print("\nNexus > Task completed successfully.")

        else:

            print(
                "\nNexus > Task did not reach confirmed completion."
            )

        messages = result.get("messages", [])

        if messages:

            final_message = messages[-1]

            print("\nNexus >")
            print(final_message.content)

        print()



# ============================================================
# 10. APPLICATION ENTRY POINT
# ============================================================


async def main():

    validate_config()

    adapter, mcp_tools = await load_mcp_tools()

    try:

        # Protect discovered MCP tools.
        protected_mcp_tools = [
            protect_mcp_tool(tool)
            for tool in mcp_tools
        ]

        # Build specialist registry.
        specialist_graphs = build_specialist_registry(llm)
        
        
        parallel_specialists = {
            "docker": specialist_graphs["docker"],
            "kubernetes": build_readonly_kubernetes_specialist(llm),
        }

        # Build general agent tool collection.
        all_tools = [
            *ALL_TOOLS,
            *protected_mcp_tools,
        ]

        print("\n[NEXUS] General tools:", len(all_tools))
        print("[NEXUS] MCP tools:", len(protected_mcp_tools))

        print(
            "[NEXUS] Registered specialists:",
            list(specialist_graphs.keys()),
        )

        # Open persistent SQLite checkpoint storage.
        async with sqlite_checkpointer() as checkpointer:

            print(
                "\n[NEXUS] Checkpoint database:",
                DB_PATH,
            )

            # Build parent graph with SQLite persistence.
            graph = build_graph(
                all_tools,
                specialist_graphs,
                parallel_specialists,
                checkpointer,
            )

            # Start CLI.
            initialize_memory_db()

            print(
                "\n[NEXUS] Memory database initialized."
            )
            await run(graph)

    finally:

        await adapter.__aexit__(
            None,
            None,
            None,
        )



# ============================================================
# 11. PYTHON ENTRY POINT
# ============================================================

def cli():
    asyncio.run(main())


if __name__ == "__main__":
    cli()
