
import os

from pathlib import Path
from contextlib import asynccontextmanager
from app.core.paths import get_data_path

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver


# Project root: nexus-ai/
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Persistent local checkpoint database

DB_PATH = get_data_path(
    "NEXUS_CHECKPOINT_DB",
    "nexus_checkpoints.sqlite",
)


@asynccontextmanager
async def sqlite_checkpointer():

    # Create the database directory if it doesn't exist.
    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Open the SQLite connection.
    async with AsyncSqliteSaver.from_conn_string(
        str(DB_PATH)
    ) as checkpointer:

        yield checkpointer
