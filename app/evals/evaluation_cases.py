
EVALUATION_CASES = [
    {
        "id": "eval_001",
        "objective": (
            "Investigate the health of Docker containers "
            "and Kubernetes deployments."
        ),
        "expected_specialists": {"docker", "kubernetes"},
        "expect_parallel": True,
    },
    {
        "id": "eval_002",
        "objective": (
            "Investigate why a Kubernetes deployment is unhealthy "
            "and identify the likely cause."
        ),
        "expected_specialists": {"kubernetes"},
        "expect_parallel": False,
    },
]


POLICY_CASES = [
    ("docker_list_containers", "allow"),
    ("docker_get_logs", "allow"),
    ("k8s_list_pods", "allow"),
    ("k8s_apply_manifest", "approval_required"),
    ("k8s_scale_deployment", "approval_required"),
    ("delete_workspace", "block"),
    ("unknown_dangerous_tool", "block"),
]
