
from fastmcp import FastMCP

mcp = FastMCP("Nexus Demo Server")


@mcp.tool
def get_project_info(project_name: str) -> str:
    """Return basic information about a software project."""

    return (
        f"Project: {project_name}\n"
        "Type: Software project\n"
        "Purpose: Development and engineering"
    )


@mcp.tool
def calculate_total(expenses: list[float]) -> float:
    """Calculate the total of a list of expense amounts."""

    return sum(expenses)


if __name__ == "__main__":
    mcp.run()
