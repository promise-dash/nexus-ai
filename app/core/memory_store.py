
import os
import re
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DB_PATH = Path(
    os.getenv(
        "NEXUS_MEMORY_DB",
        str(PROJECT_ROOT / "data" / "nexus_memory.sqlite"),
    )
)


@contextmanager
def get_connection():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        DB_PATH,
        timeout=10,
    )

    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def initialize_memory_db():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                category TEXT NOT NULL,
                source_task_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                last_accessed TEXT NOT NULL,
                access_count INTEGER DEFAULT 0,
                UNIQUE(content, source_task_id)
            )
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_memories_category
            ON memories(category)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_memories_created
            ON memories(created_at)
        """)


def tokenize(text):

    return list(dict.fromkeys(
        re.findall(r"[a-zA-Z0-9_-]{2,}", text.lower())
    ))


def save_memory(content, category, source_task_id):

    content = content.strip()

    if not content:
        return None

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute(
            """
            INSERT OR IGNORE INTO memories (
                content,
                category,
                source_task_id,
                created_at,
                last_accessed
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                content,
                category,
                source_task_id,
                now,
                now,
            ),
        )

        if cursor.rowcount == 0:

            connection.execute(
                """
                UPDATE memories
                SET last_accessed = ?
                WHERE content = ? AND source_task_id = ?
                """,
                (now, content, source_task_id),
            )

            row = connection.execute(
                """
                SELECT id FROM memories
                WHERE content = ? AND source_task_id = ?
                """,
                (content, source_task_id),
            ).fetchone()

            return row["id"] if row else None

        return cursor.lastrowid


def search_memories(query, limit=5):

    tokens = tokenize(query)

    if not tokens:
        return []

    # Search with parameterized SQL.
    # Each matching token contributes to the relevance score.
    conditions = " OR ".join(
        ["LOWER(content) LIKE ?" for _ in tokens]
    )

    parameters = [f"%{token}%" for token in tokens]

    sql = f"""
        SELECT *,
            (
                {" + ".join(
                    ["CASE WHEN LOWER(content) LIKE ? THEN 1 ELSE 0 END"
                     for _ in tokens]
                )}
            ) AS relevance
        FROM memories
        WHERE {conditions}
        ORDER BY relevance DESC, created_at DESC
        LIMIT ?
    """

    # The relevance expression and WHERE clause each need the tokens.
    parameters = (
        [f"%{token}%" for token in tokens]
        + [f"%{token}%" for token in tokens]
        + [limit]
    )

    with get_connection() as connection:

        rows = connection.execute(
            sql,
            parameters,
        ).fetchall()

        results = [dict(row) for row in rows]

        now = datetime.now(timezone.utc).isoformat()

        for memory in results:

            connection.execute(
                """
                UPDATE memories
                SET last_accessed = ?,
                    access_count = access_count + 1
                WHERE id = ?
                """,
                (now, memory["id"]),
            )

        return results


def list_memories(limit=50):

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT *
            FROM memories
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        return [dict(row) for row in rows]


def delete_memory(memory_id):

    with get_connection() as connection:

        cursor = connection.execute(
            "DELETE FROM memories WHERE id = ?",
            (memory_id,),
        )

        return cursor.rowcount > 0
