
import subprocess
from pathlib import Path

from langchain_core.tools import tool

from app.tools.filesystem import WORKSPACE
from app.core.action_control import enforce_action


TIMEOUT = 20
MAX_OUTPUT = 10_000


@tool
def run_command(command: str) -> str:
    """Run a restricted, approved diagnostic command inside the Nexus workspace."""

    enforce_action("run_command")

    allowed_commands = {
        ("python", "--version"),
        ("python", "-m", "compileall", "."),
        ("git", "status", "--short"),
        ("git", "diff"),
        ("git", "log", "-5", "--oneline"),
    }

    parts = command.strip().split()

    if not parts:
        return "Error: Empty command."

    if tuple(parts) not in allowed_commands:
        return (
            "Command rejected by Nexus security policy. "
            "This command is not in the approved command list."
        )

    try:
        result = subprocess.run(
            parts,
            cwd=str(WORKSPACE),
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            shell=False,
        )

        output = result.stdout + result.stderr

        if not output.strip():
            output = "Command completed with no output."

        if len(output) > MAX_OUTPUT:
            output = output[:MAX_OUTPUT] + "\n...[output truncated]"

        return (
            f"Exit code: {result.returncode}\n"
            f"{output}"
        )

    except subprocess.TimeoutExpired:
        return f"Command timed out after {TIMEOUT} seconds."

    except Exception as e:
        return f"Command execution failed: {str(e)}"
