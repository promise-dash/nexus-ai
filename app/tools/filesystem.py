import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_core.tools import tool

from app.core.action_control import enforce_action

load_dotenv()

WORKSPACE = Path(os.getenv("NEXUS_WORKSPACE", "./workspace")).resolve()

MAX_FILE_SIZE = 100_000

def validate_path(path: str) -> Path:
    target = (WORKSPACE / path).resolve()

    if not target.is_relative_to(WORKSPACE):
        raise ValueError("Access denied: path is outside the workspace.")

    return target


@tool
def list_files(directory: str = ".") -> list[str]:
    """List files and directories inside the Nexus workspace"""
    
    enforce_action("list_files")

    target = validate_path(directory)

    if not target.exists():
        raise FileNotFoundError(f"Directory not found: {directory}")
    if not target.is_dir():
        raise ValueError(f"Not a directory: {directory}")

    results = []

    for item in target.iterdir():
        if item.name.startswith("."):
            continue

        prefix = "[DIR] " if item.is_dir() else "[FILE] "
        results.append(prefix + str(item.relative_to(WORKSPACE)))

    return results


@tool
def read_file(file_path: str) -> str:
    """Read a text file from inside the Nexus workspace."""
    
    enforce_action("read_file")

    target = validate_path(file_path)

    if not target.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not target.is_file():
        raise ValueError(f"Not a file: {file_path}")

    content = target.read_text(encoding="utf-8")

    # Prevent excessively large files from consuming our context.
    return content[:20000]


@tool
def write_file(file_path: str, content: str) -> str:
    """Create a new file in the workspace. Refuses to overwrite existing files."""
    
    enforce_action("write_file")

    target = validate_path(file_path)

    if target.exists():
        return f"Error: {file_path} already exists. Use edit_file instead."
    if len(content.encode("utf-8")) > MAX_FILE_SIZE:
        return "Error: File exceeds maximum allowed size."

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")

    return f"Successfully created {file_path}"


@tool
def edit_file(file_path: str, old_text: str, new_text: str) -> str:
    """Replace an exact text occurrence in an existing workspace file."""
    
    enforce_action("edit_file")

    target = validate_path(file_path)

    if not target.is_file():
        return f"Error: {file_path} does not exist."

    if target.stat().st_size > MAX_FILE_SIZE:
        return "Error: File too large to edit."

    content = target.read_text(encoding="utf-8")

    occurrences = content.count(old_text)

    if occurrences == 0:
        return "Error: Target text was not found."

    if occurrences > 1:
        return "Error: Target text is ambiguous. Provide a more unique snippet."

    updated_content = content.replace(old_text, new_text, 1)

    target.write_text(updated_content, encoding="utf-8")

    return f"Successfully updated {file_path}"