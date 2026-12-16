from pathlib import Path
from langchain.mcp import MCPAdapter

async def load_mcp_tools():
    server_path = (
        Path("app/mcp_servers/demo_server.py").resolve()
    )

    adapter = MCPAdapter(server_path)

    await adapter.__aenter__()

    tools = await adapter.list_tools()

    print("\n[NEXUS MCP] Discovered tools:")

    for tool in tools:
        print(f"- {tool.name}")

    return adapter, tools
