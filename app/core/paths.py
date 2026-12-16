
import os
from pathlib import Path

from platformdirs import user_data_dir


APP_DATA_DIR = Path(
    os.getenv(
        "NEXUS_DATA_DIR",
        user_data_dir("nexus-ai", "NexusAI"),
    )
).expanduser().resolve()


def get_data_path(env_name: str, filename: str) -> Path:
    configured_path = os.getenv(env_name)

    if configured_path:
        path = Path(configured_path).expanduser()

        if not path.is_absolute():
            path = Path.cwd() / path
    else:
        path = APP_DATA_DIR / filename

    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)

    return path
