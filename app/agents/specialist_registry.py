
from app.agents.specialist_builder import build_specialist_agent
from app.agents.specialist_configs import (
    KubernetesAgentState,
    DockerAgentState,
    KUBERNETES_SYSTEM_PROMPT,
    DOCKER_SYSTEM_PROMPT,
)

from app.tools.kubernetes import KUBERNETES_TOOLS
from app.tools.docker import DOCKER_TOOLS

from app.tools.kubernetes import (
    k8s_get_cluster_info,
    k8s_list_namespaces,
    k8s_list_pods,
    k8s_list_deployments,
    k8s_get_pod_logs,
    k8s_check_rollout,
)


def build_specialist_registry(llm):

    return {
        "kubernetes": build_specialist_agent(
            llm=llm,
            tools=KUBERNETES_TOOLS,
            state_schema=KubernetesAgentState,
            system_prompt=KUBERNETES_SYSTEM_PROMPT,
        ),

        "docker": build_specialist_agent(
            llm=llm,
            tools=DOCKER_TOOLS,
            state_schema=DockerAgentState,
            system_prompt=DOCKER_SYSTEM_PROMPT,
        ),
    }



def build_readonly_kubernetes_specialist(llm):

    readonly_tools = [
        k8s_get_cluster_info,
        k8s_list_namespaces,
        k8s_list_pods,
        k8s_list_deployments,
        k8s_get_pod_logs,
        k8s_check_rollout,
    ]

    return build_specialist_agent(
        llm=llm,
        tools=readonly_tools,
        state_schema=KubernetesAgentState,
        system_prompt=(
            KUBERNETES_SYSTEM_PROMPT
            + """

STRICT READ-ONLY MODE:
You are executing a parallel investigation.
Never modify cluster resources.
Never apply manifests.
Never scale deployments.
Only inspect and report evidence.
"""
        ),
    )
