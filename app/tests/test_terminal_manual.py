from app.tools.terminal import run_command

print("Testing Python version:")
print(run_command.invoke({"command": "python --version"}))

print("\nTesting compilation:")
print(run_command.invoke({"command": "python -m compileall ."}))

print("\nTesting blocked command:")
print(run_command.invoke({"command": "powershell Get-ChildItem"}))

print("\nTesting command chaining:")
print(run_command.invoke({"command": "python --version && whoami"}))