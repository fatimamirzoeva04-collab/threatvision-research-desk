"""Check that the Anthropic API key is set up correctly.

The check never prints the key itself. It asks the API for the list of
available models, which costs nothing (no text is generated).
"""

import os

import anthropic


def mask(key: str) -> str:
    """Show only the start and the last 4 characters, e.g. 'sk-ant-...ab12'."""
    if len(key) < 12:
        return "(too short to be a real key)"
    return f"{key[:7]}...{key[-4:]}"


def check_key() -> tuple[bool, str]:
    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not key:
        return False, (
            "No key found. Create a file named .env in the project folder "
            "(copy .env.example) and put your key after ANTHROPIC_API_KEY="
        )
    if not key.startswith("sk-ant-"):
        return False, f"The key {mask(key)} doesn't look like an Anthropic API key (they start with 'sk-ant-')."

    client = anthropic.Anthropic(api_key=key)
    try:
        models = [m.id for m in client.models.list(limit=20)]
    except anthropic.AuthenticationError:
        return False, f"The key {mask(key)} was rejected. It may be mistyped, deleted, or from another account."
    except anthropic.PermissionDeniedError:
        return False, f"The key {mask(key)} is valid but lacks permission. Check the workspace settings in the Console."
    except anthropic.APIConnectionError:
        return False, "Couldn't reach the Anthropic API. Check your internet connection or firewall."
    except anthropic.APIStatusError as exc:
        return False, f"The API returned an error (HTTP {exc.status_code}). Try again in a minute."

    return True, f"Key {mask(key)} works. Models available to you include: {', '.join(models[:5])}"
