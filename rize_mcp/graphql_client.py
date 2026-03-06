"""GraphQL transport layer for Rize API access."""

from __future__ import annotations

from typing import Any

import httpx


class RizeGraphQLError(RuntimeError):
    """Raised when the Rize GraphQL API reports one or more errors."""


def _format_graphql_errors(errors: list[dict[str, Any]]) -> str:
    messages: list[str] = []
    for item in errors:
        message = item.get("message", "Unknown GraphQL error")
        path = item.get("path")
        if path:
            message = f"{message} (path: {'.'.join(str(part) for part in path)})"
        messages.append(message)
    return "; ".join(messages)


class RizeGraphQLClient:
    """Async GraphQL client with centralized error handling."""

    def __init__(self, endpoint: str, api_key: str, timeout_seconds: float = 30.0) -> None:
        self.endpoint = endpoint
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds

    async def execute(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute a GraphQL operation and return its `data` payload."""
        payload = {"query": query, "variables": variables or {}}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        timeout = httpx.Timeout(self.timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(self.endpoint, headers=headers, json=payload)
            response.raise_for_status()

        try:
            body = response.json()
        except ValueError as exc:
            raise RuntimeError("Rize API returned invalid JSON response.") from exc

        if not isinstance(body, dict):
            raise RuntimeError("Unexpected Rize API response shape (expected object).")

        errors = body.get("errors")
        if errors:
            if isinstance(errors, list):
                raise RizeGraphQLError(_format_graphql_errors(errors))
            raise RizeGraphQLError("Rize API returned an invalid GraphQL errors payload.")

        data = body.get("data")
        if data is None:
            raise RuntimeError("Rize API response is missing `data`.")
        if not isinstance(data, dict):
            raise RuntimeError("Unexpected GraphQL `data` shape (expected object).")

        return data

