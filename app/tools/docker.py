
import re
import shutil
import subprocess

from langchain_core.tools import StructuredTool
from app.core.action_control import enforce_action


TIMEOUT_SECONDS = 20
MAX_OUTPUT_CHARS = 12000


def _validate_identifier(value: str, field: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}", value):
        raise ValueError(f"Invalid {field}: {value}")
    return value


def _run_docker(args: list[str]) -> str:
    if shutil.which("docker") is None:
        return "ERROR: Docker CLI was not found."

    try:
        result = subprocess.run(
            ["docker", *args],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            shell=False,
            check=False,
        )

        output = result.stdout or result.stderr or "No output."

        if result.returncode != 0:
            return (
                f"Docker command failed (exit {result.returncode}):\n"
                f"{output[:MAX_OUTPUT_CHARS]}"
            )

        return output[:MAX_OUTPUT_CHARS]

    except subprocess.TimeoutExpired:
        return f"ERROR: Docker command timed out after {TIMEOUT_SECONDS}s."
    except OSError as exc:
        return f"ERROR: Could not execute Docker: {exc}"


def docker_list_containers(all_containers: bool = True) -> str:
    """List Docker containers."""
    enforce_action("docker_list_containers")

    args = ["ps", "--format", "table {{.ID}}\\t{{.Names}}\\t{{.Image}}\\t{{.Status}}"]

    if all_containers:
        args.insert(1, "-a")

    return _run_docker(args)


def docker_list_images() -> str:
    """List local Docker images."""
    enforce_action("docker_list_images")

    return _run_docker([
        "images",
        "--format",
        "table {{.Repository}}\\t{{.Tag}}\\t{{.ID}}\\t{{.Size}}",
    ])


def docker_inspect_container(container_id: str) -> str:
    """Inspect a Docker container."""
    enforce_action("docker_inspect_container")

    container_id = _validate_identifier(container_id, "container ID")

    return _run_docker(["inspect", container_id])


def docker_get_logs(
    container_id: str,
    tail_lines: int = 100,
) -> str:
    """Retrieve recent logs from a Docker container."""
    enforce_action("docker_get_logs")

    container_id = _validate_identifier(container_id, "container ID")

    if not 1 <= tail_lines <= 500:
        raise ValueError("tail_lines must be between 1 and 500.")

    return _run_docker([
        "logs",
        "--tail",
        str(tail_lines),
        container_id,
    ])


def docker_inspect_image(image: str) -> str:
    """Inspect a local Docker image."""
    enforce_action("docker_inspect_image")

    image = _validate_identifier(image, "image")

    return _run_docker(["image", "inspect", image])


DOCKER_TOOLS = [
    StructuredTool.from_function(docker_list_containers),
    StructuredTool.from_function(docker_list_images),
    StructuredTool.from_function(docker_inspect_container),
    StructuredTool.from_function(docker_get_logs),
    StructuredTool.from_function(docker_inspect_image),
]
