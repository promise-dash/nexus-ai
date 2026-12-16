
from langchain_openai import ChatOpenAI

from app.core.planner import create_plan


model = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
)

objective = """
Inspect my existing Python project.
Identify potential structural issues.
Fix the most important issue.
Verify that the fix works.
"""

plan = create_plan(model, objective)

print("\nOBJECTIVE:")
print(plan.objective)

print("\nEXECUTION PLAN:")

for step in plan.steps:
    print(f"\n{step.id}. {step.description}")
    print(f"Status: {step.status}")
