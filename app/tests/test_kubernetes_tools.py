
from app.tools.kubernetes import KUBERNETES_TOOLS

for tool in KUBERNETES_TOOLS:
    print(f"\n{'=' * 60}")
    print(f"Testing: {tool.name}")

    try:
        if tool.name == "k8s_list_pods":
            result = tool.invoke({"namespace": "default"})
        elif tool.name == "k8s_get_deployments":
            result = tool.invoke({"namespace": "default"})
        elif tool.name == "k8s_get_pod_logs":
            # No pod exists yet; we'll test this after deploying one.
            print("Skipped: requires a pod.")
            continue
        else:
            result = tool.invoke({})

        print(result)

    except Exception as exc:
        print(f"FAILED: {exc}")