"""Settings, read from environment variables (and a local .env file).

Secrets such as API keys are never written in code. They are read from the
environment at runtime.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Loads values from ".env" into the environment, if the file exists.
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class FetchSettings:
    # A generic, honest name for our client. It contains no personal details.
    user_agent: str = "ResearchDeskPrototype/0.1 (non-commercial research prototype)"
    timeout_seconds: float = 20.0
    max_bytes: int = 5_000_000  # Refuse pages larger than about 5 MB.
    min_text_chars: int = 300  # Less text than this usually means a paywall or a JavaScript-only page.


def db_path() -> Path:
    raw = os.getenv("RESEARCH_DB_PATH", "data/research.db")
    path = Path(raw)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path
