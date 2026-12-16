from enum import Enum

class ActionDecision(str, Enum):
    ALLOW = "allow"
    APPROVAL_REQUIRED = "approval_required"
    BLOCK = "block"


def evaluate_action(action: str) -> ActionDecision:
    """
    Central policy for Nexus actions.
    """

    safe_actions = {
        "list_files",
        "read_file",
        "write_file",
        "edit_file",
        "run_command",
        "get_project_info",
        "calculate_total",
        "k8s_get_cluster_info",
        "k8s_list_namespaces",
        "k8s_list_pods",
        "k8s_get_deployments",
        "k8s_get_pod_logs",
        "k8s_check_rollout",
        "docker_list_containers",
        "docker_list_images",
        "docker_inspect_container",
        "docker_get_logs",
        "docker_inspect_image",
    }

    approval_actions = {
        "delete_file",
        "run_shell",
        "install_dependency",
        "git_push",
        "deploy",
        "k8s_apply_manifest",
        "k8s_scale_deployment",
    }

    blocked_actions = {
        "delete_workspace",
        "execute_unrestricted_shell",
    }

    if action in blocked_actions:
        return ActionDecision.BLOCK

    if action in approval_actions:
        return ActionDecision.APPROVAL_REQUIRED

    if action in safe_actions:
        return ActionDecision.ALLOW

    return ActionDecision.BLOCK