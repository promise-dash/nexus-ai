
import os


def validate_config():
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL")

    errors = []

    if not api_key:
        errors.append("OPENAI_API_KEY is missing.")

    if not model:
        errors.append("OPENAI_MODEL is missing.")

    if errors:
        raise RuntimeError(
            "Nexus configuration error:\n- "
            + "\n- ".join(errors)
        )
