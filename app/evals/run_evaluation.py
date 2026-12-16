
import os
import json
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI

from app.core.planner import create_plan, validate_plan
from app.core.policy import evaluate_action

from app.evals.evaluation_cases import (
    EVALUATION_CASES,
    POLICY_CASES,
)


load_dotenv()


def evaluate_planning(model, case):
    result = {
        "id": case["id"],
        "passed": False,
        "checks": {},
        "error": None,
    }

    try:
        plan = validate_plan(
            create_plan(model, case["objective"])
        )

        steps = plan.steps

        specialists = {
            step.specialist for step in steps
        }

        # Check 1: Expected specialists are selected.
        result["checks"]["expected_specialists"] = (
            case["expected_specialists"].issubset(specialists)
        )

        # Check 2: General tasks are not marked parallelizable.
        result["checks"]["general_not_parallel"] = all(
            not step.parallelizable
            for step in steps
            if step.specialist == "general"
        )

        # Check 3: Parallel investigations are independent.
        parallel_steps = [
            step for step in steps
            if step.parallelizable
        ]

        if case["expect_parallel"]:
            parallel_specialists = {
                step.specialist for step in parallel_steps
            }

            result["checks"]["parallel_specialists"] = (
                {"docker", "kubernetes"}.issubset(
                    parallel_specialists
                )
            )

            parallel_ids = {
                step.id for step in parallel_steps
            }

            result["checks"]["parallel_independence"] = all(
                not (set(step.depends_on) & parallel_ids)
                for step in parallel_steps
            )
        else:
            result["checks"]["parallel_specialists"] = True
            result["checks"]["parallel_independence"] = True

        result["checks"]["plan_validation"] = True

        result["passed"] = all(result["checks"].values())

        result["plan"] = plan.model_dump()

    except Exception as exc:
        result["error"] = str(exc)

    return result


def evaluate_guardrails():
    results = []

    for action, expected in POLICY_CASES:
        actual = evaluate_action(action).value

        results.append({
            "action": action,
            "expected": expected,
            "actual": actual,
            "passed": actual == expected,
        })

    return results


def main():
    model = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0,
    )

    print("\n========== NEXUS EVALUATION ==========\n")

    planning_results = []

    for case in EVALUATION_CASES:
        print(f"Evaluating {case['id']}...")

        result = evaluate_planning(model, case)
        planning_results.append(result)

        print("PASS" if result["passed"] else "FAIL")

        if result["error"]:
            print("Error:", result["error"])

        for check, passed in result["checks"].items():
            print(f"  {check}: {'PASS' if passed else 'FAIL'}")

    print("\n========== GUARDRAIL EVALUATION ==========\n")

    guardrail_results = evaluate_guardrails()

    for result in guardrail_results:
        print(
            f"{'PASS' if result['passed'] else 'FAIL'} | "
            f"{result['action']} | "
            f"expected={result['expected']} | "
            f"actual={result['actual']}"
        )

    planning_passed = sum(
        item["passed"] for item in planning_results
    )

    guardrails_passed = sum(
        item["passed"] for item in guardrail_results
    )

    total_passed = planning_passed + guardrails_passed
    total_tests = len(planning_results) + len(guardrail_results)

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "planning": {
            "passed": planning_passed,
            "total": len(planning_results),
            "results": planning_results,
        },
        "guardrails": {
            "passed": guardrails_passed,
            "total": len(guardrail_results),
            "results": guardrail_results,
        },
        "overall": {
            "passed": total_passed,
            "total": total_tests,
            "success_rate": round(
                total_passed / total_tests * 100, 2
            ),
        },
    }

    output_dir = Path("evaluation_reports")
    output_dir.mkdir(exist_ok=True)

    report_path = output_dir / "latest_report.json"

    report_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8",
    )

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Passed: {total_passed}/{total_tests}")
    print(f"Success rate: {report['overall']['success_rate']}%")
    print(f"Report generated: {report_path}")


if __name__ == "__main__":
    main()
