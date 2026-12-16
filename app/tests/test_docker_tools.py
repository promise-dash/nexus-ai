
from app.tools.docker import DOCKER_TOOLS

for tool in DOCKER_TOOLS:
    print(f"\n{'=' * 60}")
    print(f"Testing: {tool.name}")

    try:
        if tool.name == "docker_list_containers":
            result = tool.invoke({"all_containers": True})

        elif tool.name == "docker_list_images":
            result = tool.invoke({})

        else:
            print("Skipped: Requires an existing container or image.")
            continue

        print(result)

    except Exception as exc:
        print(f"FAILED: {exc}")
