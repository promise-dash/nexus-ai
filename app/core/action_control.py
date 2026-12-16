from app.core.policy import evaluate_action, ActionDecision
from langgraph.types import interrupt

def enforce_action(action: str) -> None:
    decision = evaluate_action(action)

    if decision == ActionDecision.ALLOW:
        return
    if decision ==  ActionDecision.APPROVAL_REQUIRED:

        approval = interrupt({
            "type": "action_approval",
            "action": action,
            "message": f"Nexus wants permission to perform {action}"
        })

        if approval is True:
            return
        
        raise PermissionError(
            f"Human rejected action: '{action}'"
        )
    
    raise PermissionError(
        f"Action '{action}' is blocked by Nexus security policy."
    )