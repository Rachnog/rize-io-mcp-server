"""Configuration loading for the Rize MCP server."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


DEFAULT_RIZE_ENDPOINT = "https://api.rize.io/api/v1/graphql"
REPO_ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    """Runtime configuration resolved from environment variables."""

    api_key: str
    endpoint: str = DEFAULT_RIZE_ENDPOINT
    timeout_seconds: float = 30.0


def load_settings() -> Settings:
    """Load and validate configuration from environment."""
    # Load the repo-local .env deterministically, even if the process starts elsewhere.
    load_dotenv(REPO_ROOT / ".env")

    api_key = (os.getenv("RIZE_API_KEY") or "").strip()
    if not api_key:
        raise RuntimeError(
            "Missing required environment variable RIZE_API_KEY. "
            "Create an API key in Rize Settings > API and set it before starting the server."
        )

    endpoint = (os.getenv("RIZE_ENDPOINT") or DEFAULT_RIZE_ENDPOINT).strip()
    timeout_raw = (os.getenv("RIZE_HTTP_TIMEOUT_SECONDS") or "30").strip()
    try:
        timeout_seconds = float(timeout_raw)
    except ValueError as exc:
        raise RuntimeError(
            f"Invalid RIZE_HTTP_TIMEOUT_SECONDS value: {timeout_raw!r}. Expected a number."
        ) from exc

    if timeout_seconds <= 0:
        raise RuntimeError("RIZE_HTTP_TIMEOUT_SECONDS must be greater than 0.")

    return Settings(api_key=api_key, endpoint=endpoint, timeout_seconds=timeout_seconds)

