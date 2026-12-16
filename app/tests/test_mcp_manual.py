
import asyncio
from pathlib import Path

from langchain.mcp import MCPAdapter


async def main():
    server_path = Path(
        "app/mcp_servers/demo_server.py"
    ).resolve()

    async with MCPAdapter(server_path) as adapter:
        tools = await adapter.list_tools()

        print("\nDiscovered MCP tools:")

        for tool in tools:
            print(f"\nName: {tool.name}")
            print(f"Description: {tool.description}")
            print(f"Arguments: {tool.args}")

        # Test one discovered tool
        calculate_tool = next(
            tool for tool in tools
            if tool.name == "calculate_total"
        )

        result = await calculate_tool.ainvoke({
            "expenses": [100, 250, 150]
        })

        print("\nTool execution result:", result)


if __name__ == "__main__":
    asyncio.run(main())
