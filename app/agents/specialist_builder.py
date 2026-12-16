
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode


def build_specialist_agent(
    llm,
    tools,
    state_schema,
    system_prompt
):
    llm_with_tools = llm.bind_tools(tools)

    async def agent_node(state):
        messages = [
            SystemMessage(content=system_prompt),
            *state["messages"]
        ]

        if not state["messages"]:
            messages.append(HumanMessage(content=state["task"]))

        response = await llm_with_tools.ainvoke(messages)

        return {"messages": [response]}

    def route_agent(state):
        last_message = state["messages"][-1]

        if getattr(last_message, "tool_calls", None):
            return "tools"

        return END

    graph = StateGraph(state_schema)

    graph.add_node("agent", agent_node)
    graph.add_node("tools", ToolNode(tools))

    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route_agent)
    graph.add_edge("tools", "agent")

    return graph.compile()
