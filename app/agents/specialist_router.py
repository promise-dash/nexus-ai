
from langchain_core.messages import SystemMessage


async def specialist_router(state, llm):

    task = (
        state.get("specialist_task")
        or state.get("objective", "")
    )

    available = {"docker", "kubernetes"}

    response = await llm.ainvoke([
        SystemMessage(
            content=f"""
You are Nexus's specialist router.

Available specialists:
- docker
- kubernetes
- general

Choose the most appropriate specialist.

Return exactly one name from the list.
Use general when neither domain specialist is appropriate.

Task:
{task}
"""
        )
    ])

    selected = response.content.strip().lower()

    if selected not in available | {"general"}:
        selected = "general"

    return {
        "selected_specialist": selected
    }
