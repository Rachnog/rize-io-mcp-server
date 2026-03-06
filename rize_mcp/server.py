"""FastMCP server exposing tools for the Rize GraphQL API."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from mcp.server.fastmcp import FastMCP

from rize_mcp.config import load_settings
from rize_mcp.graphql_client import RizeGraphQLClient, RizeGraphQLError


settings = load_settings()
client = RizeGraphQLClient(
    endpoint=settings.endpoint,
    api_key=settings.api_key,
    timeout_seconds=settings.timeout_seconds,
)
mcp = FastMCP("rize-time-tracker")


def _is_date_only(value: str) -> bool:
    return "T" not in value and len(value) == 10


def _validate_date_or_datetime(value: str, param_name: str) -> None:
    if _is_date_only(value):
        try:
            date.fromisoformat(value)
            return
        except ValueError as exc:
            raise ValueError(
                f"{param_name} must be YYYY-MM-DD or ISO-8601 datetime."
            ) from exc

    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{param_name} must be YYYY-MM-DD or ISO-8601 datetime.") from exc


def _as_datetime_range_bound(value: str, *, is_end: bool) -> str:
    if _is_date_only(value):
        return f"{value}T23:59:59Z" if is_end else f"{value}T00:00:00Z"
    return value


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _normalize_graphql_result(
    data: dict[str, Any], root_field: str, *, operation: str
) -> dict[str, Any]:
    payload = data.get(root_field)
    if payload is None:
        return {"ok": False, "operation": operation, "error": f"Missing `{root_field}` in GraphQL response."}
    return {"ok": True, "operation": operation, "data": payload}


def _normalize_time_entries_payload(payload: Any) -> dict[str, Any]:
    """Normalize list/connection-shaped payloads into one stable structure."""
    if isinstance(payload, dict):
        nodes = payload.get("nodes")
        if isinstance(nodes, list):
            return {
                "items": nodes,
                "count": len(nodes),
                "pageInfo": payload.get("pageInfo"),
            }
    if isinstance(payload, list):
        return {"items": payload, "count": len(payload), "pageInfo": None}
    return {"items": [], "count": 0, "pageInfo": None}


@mcp.tool()
async def get_current_user() -> dict[str, Any]:
    """Return the current authenticated Rize user profile."""
    query_variants: list[tuple[str, str]] = [
        (
            "user-email-and-name",
            """
            query GetCurrentUser {
              currentUser {
                email
                firstName
                lastName
              }
            }
            """,
        ),
        (
            "user-email-only",
            """
            query GetCurrentUserEmailOnly {
              currentUser {
                email
              }
            }
            """,
        ),
    ]

    errors: list[str] = []
    for label, query in query_variants:
        try:
            data = await client.execute(query)
            result = _normalize_graphql_result(data, "currentUser", operation="get_current_user")
            if result.get("ok"):
                result["schema_variant"] = label
            return result
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{label}: {exc}")

    return {
        "ok": False,
        "operation": "get_current_user",
        "error": "Could not query currentUser with supported field variants.",
        "attempts": errors,
    }


@mcp.tool()
async def get_projects(limit: int = 50, after: str | None = None) -> dict[str, Any]:
    """List projects with cursor pagination support."""
    if limit <= 0:
        raise ValueError("limit must be greater than 0.")
    if limit > 200:
        raise ValueError("limit must be <= 200.")

    query = """
    query GetProjects($first: Int!, $after: String) {
      projects(first: $first, after: $after) {
        nodes {
          id
          name
          client {
            id
            name
          }
        }
        pageInfo {
          hasNextPage
          endCursor
        }
      }
    }
    """
    variables = {"first": limit, "after": _clean_optional(after)}
    try:
        data = await client.execute(query, variables)
        return _normalize_graphql_result(data, "projects", operation="get_projects")
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "operation": "get_projects", "error": str(exc)}


@mcp.tool()
async def get_time_entries(
    from_date: str | None = None,
    to_date: str | None = None,
    limit: int = 100,
    after: str | None = None,
) -> dict[str, Any]:
    """Fetch time entries with optional date range filtering."""
    if limit <= 0:
        raise ValueError("limit must be greater than 0.")
    if limit > 500:
        raise ValueError("limit must be <= 500.")

    from_date_clean = _clean_optional(from_date)
    to_date_clean = _clean_optional(to_date)

    if from_date_clean:
        _validate_date_or_datetime(from_date_clean, "from_date")
    if to_date_clean:
        _validate_date_or_datetime(to_date_clean, "to_date")

    start_time = _as_datetime_range_bound(from_date_clean, is_end=False) if from_date_clean else None
    end_time = _as_datetime_range_bound(to_date_clean, is_end=True) if to_date_clean else None

    sessions_query = """
    query GetSessions($startTime: ISO8601DateTime, $endTime: ISO8601DateTime) {
      sessions(startTime: $startTime, endTime: $endTime) {
        id
        title
        description
        type
        startTime
        endTime
      }
    }
    """
    task_time_entries_query = """
    query GetTaskTimeEntries($startTime: ISO8601DateTime, $endTime: ISO8601DateTime) {
      taskTimeEntries(startTime: $startTime, endTime: $endTime) {
        id
        description
        duration
        startTime
        endTime
        task {
          id
          name
        }
      }
    }
    """
    variables = {"startTime": start_time, "endTime": end_time}

    attempts: list[tuple[str, str, str]] = [
        ("sessions", sessions_query, "sessions ISO8601DateTime"),
        ("taskTimeEntries", task_time_entries_query, "taskTimeEntries ISO8601DateTime"),
    ]

    errors: list[str] = []
    for root_field, query, label in attempts:
        try:
            data = await client.execute(query, variables)
            payload = data.get(root_field)
            normalized = _normalize_time_entries_payload(payload)

            items = normalized.get("items", [])
            if isinstance(items, list):
                items.sort(key=lambda item: (item or {}).get("startTime", ""), reverse=True)
                normalized["items"] = items[:limit]
                normalized["count"] = len(normalized["items"])

            return {
                "ok": True,
                "operation": "get_time_entries",
                "schema_variant": label,
                "source_count": len(items) if isinstance(items, list) else 0,
                "filter_applied": bool(from_date_clean or to_date_clean),
                "data": normalized,
            }
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{label}: {exc}")

    return {
        "ok": False,
        "operation": "get_time_entries",
        "error": "Could not fetch time entries from sessions or taskTimeEntries.",
        "attempts": errors,
    }


@mcp.tool()
async def create_time_entry(
    project_id: str,
    description: str,
    duration_minutes: int,
    started_at: str | None = None,
) -> dict[str, Any]:
    """Create a manual time entry in Rize."""
    project_id_clean = project_id.strip()
    description_clean = description.strip()
    started_at_clean = _clean_optional(started_at)

    if not project_id_clean:
        raise ValueError("project_id is required.")
    if not description_clean:
        raise ValueError("description is required.")
    if duration_minutes <= 0:
        raise ValueError("duration_minutes must be greater than 0.")
    if started_at_clean:
        _validate_date_or_datetime(started_at_clean, "started_at")

    mutation_standard = """
    mutation CreateTimeEntry($input: CreateTimeEntryInput!) {
      createTimeEntry(input: $input) {
        id
        description
        duration
        startTime
        endTime
        startedAt
        endedAt
      }
    }
    """
    mutation_minimal = """
    mutation CreateTimeEntryMinimal($input: CreateTimeEntryInput!) {
      createTimeEntry(input: $input) {
        id
      }
    }
    """
    mutation_variants = [("standard-fields", mutation_standard), ("minimal-id-only", mutation_minimal)]

    base_payload: dict[str, Any] = {
        "projectId": project_id_clean,
        "description": description_clean,
        "duration": duration_minutes * 60,
    }
    payload_variants: list[tuple[str, dict[str, Any]]] = [("base", dict(base_payload))]
    if started_at_clean:
        payload_with_started_at = dict(base_payload)
        payload_with_started_at["startedAt"] = _as_datetime_range_bound(started_at_clean, is_end=False)
        payload_with_start_time = dict(base_payload)
        payload_with_start_time["startTime"] = _as_datetime_range_bound(started_at_clean, is_end=False)
        payload_variants.append(("with-startedAt", payload_with_started_at))
        payload_variants.append(("with-startTime", payload_with_start_time))

    errors: list[str] = []
    for mutation_label, mutation in mutation_variants:
        for payload_label, input_payload in payload_variants:
            try:
                data = await client.execute(mutation, {"input": input_payload})
                result = _normalize_graphql_result(data, "createTimeEntry", operation="create_time_entry")
                if result.get("ok"):
                    result["schema_variant"] = f"{mutation_label} + {payload_label}"
                return result
            except RizeGraphQLError as exc:
                errors.append(f"{mutation_label} + {payload_label}: {exc}")
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{mutation_label} + {payload_label}: {exc}")

    return {
        "ok": False,
        "operation": "create_time_entry",
        "error": "Could not create time entry with supported mutation/input variants.",
        "attempts": errors,
    }


def main() -> None:
    """Entrypoint for CLI/script execution."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()

