
import re
import shutil
import subprocess
import os
from langchain_core.tools import StructuredTool

from app.core.action_control import enforce_action
from pathlib import Path


WORKSPACE = Path(os.getenv("NEXUS_WORKSPACE", "./workspace")).resolve()

TIMEOUT_SECONDS = 15
MAX_OUTPUT_CHARS = 12000

# Keep resource types explicit. Never accept arbitrary kubectl arguments.
ALLOWED_RESOURCES = {
    "pods",
    "deployments",
    "services",
    "replicasets",
    "nodes",
}

def _validate_name(value: str, field: str) -> str:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,62}", value):
        raise ValueError(f"Invalid {field}: {value}")
    return value

def _run_kubectl(args: list[str]) -> str:
    if shutil.which("kubectl") is None:
        return "ERROR: kubectl was not found. Install it and check PATH."

    try:
        result = subprocess.run(
            ["kubectl", *args],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            shell=False,
            check=False,
        )

        output = result.stdout or result.stderr or "Command returned no output."

        if result.returncode != 0:
            return f"kubectl failed (exit {result.returncode}):\n{output[:MAX_OUTPUT_CHARS]}"

        return output[:MAX_OUTPUT_CHARS]

    except subprocess.TimeoutExpired:
        return f"ERROR: kubectl timed out after {TIMEOUT_SECONDS} seconds."
    except OSError as exc:
        return f"ERROR: Could not execute kubectl: {exc}"

def k8s_get_cluster_info() -> str:
    """Get the current Kubernetes context and cluster endpoint."""
    enforce_action("k8s_get_cluster_info")

    context = _run_kubectl(["config", "current-context"])
    cluster = _run_kubectl(["cluster-info"])

    return f"Current context:\n{context}\nCluster information:\n{cluster}"

def k8s_list_namespaces() -> str:
    """List namespaces in the current Kubernetes cluster."""
    enforce_action("k8s_list_namespaces")
    return _run_kubectl(["get", "namespaces", "-o", "wide"])

def k8s_list_pods(namespace: str = "default") -> str:
    """List pods in a specified namespace."""
    enforce_action("k8s_list_pods")
    namespace = _validate_name(namespace, "namespace")

    return _run_kubectl([
        "get", "pods",
        "--namespace", namespace,
        "-o", "wide",
    ])

def k8s_list_deployments(namespace: str = "default") -> str:
    """List deployments and their availability in a namespace."""
    enforce_action("k8s_get_deployments")
    namespace = _validate_name(namespace, "namespace")

    return _run_kubectl([
        "get", "deployments",
        "--namespace", namespace,
        "-o", "wide",
    ])

def k8s_get_pod_logs(
    pod_name: str,
    namespace: str = "default",
    tail_lines: int = 100,
) -> str:
    """Read the most recent logs from a pod."""
    enforce_action("k8s_get_pod_logs")

    pod_name = _validate_name(pod_name, "pod name")
    namespace = _validate_name(namespace, "namespace")

    if not 1 <= tail_lines <= 500:
        raise ValueError("tail_lines must be between 1 and 500.")

    return _run_kubectl([
        "logs", pod_name,
        "--namespace", namespace,
        "--tail", str(tail_lines),
    ])


def _resolve_manifest_path(manifest_path: str) -> Path:
    candidate = Path(manifest_path)

    if not candidate.is_absolute():
        candidate = WORKSPACE / candidate

    resolved = candidate.resolve()

    # Prevent access outside the Nexus workspace.
    if not resolved.is_relative_to(WORKSPACE):
        raise ValueError("Manifest must be inside the Nexus workspace.")

    if not resolved.is_file():
        raise ValueError("Manifest file does not exist.")

    if resolved.suffix.lower() not in {".yaml", ".yml"}:
        raise ValueError("Only YAML manifests are supported.")

    if resolved.stat().st_size > 256_000:
        raise ValueError("Manifest exceeds the 256 KB size limit.")

    return resolved


def k8s_apply_manifest(manifest_path: str) -> str:
    """Apply a Kubernetes YAML manifest. Requires explicit approval."""
    enforce_action("k8s_apply_manifest")

    path = _resolve_manifest_path(manifest_path)

    return _run_kubectl([
        "apply",
        "-f",
        str(path),
    ])


def k8s_scale_deployment(
    deployment_name: str,
    namespace: str,
    replicas: int,
) -> str:
    """Scale a deployment. Requires explicit approval."""
    enforce_action("k8s_scale_deployment")

    deployment_name = _validate_name(deployment_name, "deployment name")
    namespace = _validate_name(namespace, "namespace")

    if not 0 <= replicas <= 5:
        raise ValueError("Replicas must be between 0 and 5.")

    return _run_kubectl([
        "scale",
        f"deployment/{deployment_name}",
        "--namespace",
        namespace,
        f"--replicas={replicas}",
    ])


def k8s_check_rollout(
    deployment_name: str,
    namespace: str,
    timeout_seconds: int = 60,
) -> str:
    """Wait for a deployment rollout to complete and report its status."""

    enforce_action("k8s_check_rollout")

    deployment_name = _validate_name(
        deployment_name, "deployment name"
    )
    namespace = _validate_name(namespace, "namespace")

    if not 1 <= timeout_seconds <= 120:
        raise ValueError("Timeout must be between 1 and 120 seconds.")

    return _run_kubectl([
        "rollout",
        "status",
        f"deployment/{deployment_name}",
        "--namespace",
        namespace,
        f"--timeout={timeout_seconds}s",
    ])



KUBERNETES_TOOLS = [
    StructuredTool.from_function(k8s_get_cluster_info),
    StructuredTool.from_function(k8s_list_namespaces),
    StructuredTool.from_function(k8s_list_pods),
    StructuredTool.from_function(k8s_list_deployments),
    StructuredTool.from_function(k8s_get_pod_logs),
    StructuredTool.from_function(k8s_apply_manifest),
    StructuredTool.from_function(k8s_scale_deployment),
    StructuredTool.from_function(k8s_check_rollout),
]