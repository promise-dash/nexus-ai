import asyncio

from app.main import llm
from app.tools.kubernetes import (
    k8s_get_cluster_info,
    k8s_list_namespaces,
    k8s_list_pods,
    k8s_list_deployments,
    k8s_get_pod_logs,
    k8s_check_rollout,
)
from app.agents.kubernetes_agent import build_kubernetes_agent


async def main():

    tools = [
        k8s_get_cluster_info,
        k8s_list_namespaces,
        k8s_list_pods,
        k8s_list_deployments,
        k8s_get_pod_logs,
        k8s_check_rollout,
    ]

    agent = build_kubernetes_agent(llm, tools)

    result = await agent.ainvoke({
        "task": (
            "Inspect the nginx-app deployment in nexus-demo. "
            "Check its replicas, pod status and rollout health. "
            "Report your findings."
        ),
        "messages": [],
    })

    print("\nNEXUS KUBERNETES SPECIALIST")
    print(result["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())