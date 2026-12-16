
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

from app.core.action_control import enforce_action


def approval_test_node(state):
    enforce_action("run_shell")
    return {"result": "Action executed after approval"}


builder = StateGraph(dict)

builder.add_node("approval_test", approval_test_node)
builder.add_edge(START, "approval_test")
builder.add_edge("approval_test", END)

test_graph = builder.compile(checkpointer=MemorySaver())

config = {
    "configurable": {
        "thread_id": "hitl-manual-test-001"
    }
}

# Initial execution: should pause
result = test_graph.invoke(
    {"result": None},
    config=config
)

print("\nInitial result:")
print(result)

assert "__interrupt__" in result

# Resume after approving
result = test_graph.invoke(
    Command(resume=True),
    config=config
)

print("\nResumed result:")
print(result)

assert result["result"] == "Action executed after approval"

print("\nHITL approval test passed!")
