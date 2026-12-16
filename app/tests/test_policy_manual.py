from app.core.policy import evaluate_action, ActionDecision


assert evaluate_action("read_file") == ActionDecision.ALLOW

assert evaluate_action("write_file") == ActionDecision.ALLOW

assert evaluate_action("edit_file") == ActionDecision.ALLOW

assert evaluate_action("run_shell") == ActionDecision.APPROVAL_REQUIRED

assert evaluate_action("deploy") == ActionDecision.APPROVAL_REQUIRED

assert evaluate_action("delete_workspace") == ActionDecision.BLOCK

assert evaluate_action("unknown_tool") == ActionDecision.BLOCK

print("All policy checks passed!")