
from app.core.memory_store import (
    initialize_memory_db,
    save_memory,
    search_memories,
    delete_memory,
)


def main():

    initialize_memory_db()

    task_id = "manual-memory-test"

    memory_id = save_memory(
        content=(
            "The Nexus demo application is deployed "
            "in namespace nexus-demo."
        ),
        category="kubernetes",
        source_task_id=task_id,
    )

    assert memory_id is not None

    results = search_memories(
        "Nexus application Kubernetes namespace",
        limit=5,
    )

    assert any(
        item["id"] == memory_id
        for item in results
    )

    print("Memory storage: PASS")
    print("Memory retrieval: PASS")

    assert delete_memory(memory_id)

    print("Memory deletion: PASS")


if __name__ == "__main__":
    main()
