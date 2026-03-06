import os

import pytest

os.environ.setdefault("RIZE_API_KEY", "test-key")

from rize_mcp.graphql_client import RizeGraphQLError
from rize_mcp import server


def test_validate_date_or_datetime_accepts_supported_formats() -> None:
    server._validate_date_or_datetime("2026-03-06", "from_date")
    server._validate_date_or_datetime("2026-03-06T09:00:00Z", "from_date")


def test_validate_date_or_datetime_rejects_invalid_formats() -> None:
    with pytest.raises(ValueError):
        server._validate_date_or_datetime("03/06/2026", "from_date")


@pytest.mark.asyncio
async def test_get_current_user_fallback_query(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"count": 0}

    async def fake_execute(query: str, variables=None):  # type: ignore[no-untyped-def]
        calls["count"] += 1
        if "firstName" in query:
            raise RuntimeError("Field firstName missing")
        return {"currentUser": {"email": "user@example.com"}}

    monkeypatch.setattr(server.client, "execute", fake_execute)
    result = await server.get_current_user()

    assert result["ok"] is True
    assert result["data"]["email"] == "user@example.com"
    assert result["schema_variant"] == "user-email-only"
    assert calls["count"] == 2


@pytest.mark.asyncio
async def test_get_time_entries_prefers_sessions(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_execute(query: str, variables=None):  # type: ignore[no-untyped-def]
        if "sessions(" in query:
            return {
                "sessions": [
                    {"id": "1", "startTime": "2026-03-06T12:00:00Z", "endTime": "2026-03-06T12:20:00Z"},
                    {"id": "2", "startTime": "2026-03-06T13:00:00Z", "endTime": "2026-03-06T13:20:00Z"},
                ]
            }
        raise RuntimeError("unexpected query")

    monkeypatch.setattr(server.client, "execute", fake_execute)
    result = await server.get_time_entries(from_date="2026-03-06", to_date="2026-03-06", limit=1)

    assert result["ok"] is True
    assert result["schema_variant"] == "sessions ISO8601DateTime"
    assert result["source_count"] == 2
    assert result["data"]["count"] == 1
    assert result["data"]["items"][0]["id"] == "2"


@pytest.mark.asyncio
async def test_get_time_entries_falls_back_to_task_entries(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"count": 0}

    async def fake_execute(query: str, variables=None):  # type: ignore[no-untyped-def]
        calls["count"] += 1
        if "sessions(" in query:
            raise RuntimeError("sessions unavailable")
        return {"taskTimeEntries": [{"id": "t1", "startTime": "2026-03-06T10:00:00Z"}]}

    monkeypatch.setattr(server.client, "execute", fake_execute)
    result = await server.get_time_entries(from_date="2026-03-06", to_date="2026-03-06")

    assert result["ok"] is True
    assert result["schema_variant"] == "taskTimeEntries ISO8601DateTime"
    assert result["source_count"] == 1
    assert calls["count"] == 2


@pytest.mark.asyncio
async def test_create_time_entry_mutation_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"count": 0}

    async def fake_execute(query: str, variables=None):  # type: ignore[no-untyped-def]
        calls["count"] += 1
        if "startTime" in query and "startedAt" in query:
            raise RizeGraphQLError("Field startedAt missing")
        return {"createTimeEntry": {"id": "new-entry"}}

    monkeypatch.setattr(server.client, "execute", fake_execute)
    result = await server.create_time_entry(
        project_id="project-1",
        description="Public release prep",
        duration_minutes=30,
        started_at="2026-03-06T09:00:00Z",
    )

    assert result["ok"] is True
    assert result["data"]["id"] == "new-entry"
    assert "schema_variant" in result
    assert calls["count"] >= 1
