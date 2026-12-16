
from langchain_core.tools import StructuredTool

from app.core.action_control import enforce_action


def protect_mcp_tool(mcp_tool):

    async def guarded_call(**kwargs):
        enforce_action(mcp_tool.name)
        return await mcp_tool.ainvoke(kwargs)

    return StructuredTool.from_function(
        coroutine=guarded_call,
        name=mcp_tool.name,
        description=mcp_tool.description,
        args_schema=mcp_tool.args_schema,
    )
