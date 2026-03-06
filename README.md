# Rize MCP Server

MCP server for [Rize.io](https://rize.io) that connects Rize GraphQL data to Claude Code.

This project is designed for:
- developers who want Rize data inside Claude workflows
- teams that need a transparent, auditable integration
- users who prefer self-hosted/local stdio MCP servers

## Features

- `get_current_user` - fetch the authenticated user profile
- `get_projects` - list projects with pagination support
- `get_time_entries` - fetch time entries (schema-aware fallback: `sessions` then `taskTimeEntries`)
- `create_time_entry` - create manual time entries with schema-compatible mutation fallback

## Requirements

- Python 3.10+
- [uv](https://github.com/astral-sh/uv) (recommended)
- Rize Pro plan API key (`Rize > Settings > API`)
- Claude Code CLI installed and authenticated

## Quickstart

1) Clone and enter the repo

```bash
git clone https://github.com/<your-org-or-user>/rize-io-mcp-server.git
cd rize-io-mcp-server
```

2) Create environment file

```bash
cp .env.example .env
```

3) Edit `.env` and set your key

```bash
RIZE_API_KEY=your-rize-api-key
```

4) Install dependencies

```bash
uv sync
```

## Connect to Claude Code (stdio)

Register server:

```bash
claude mcp add-json rize-tracker '{"type":"stdio","command":"uv","args":["run","--directory","/absolute/path/to/rize-io-mcp-server","python","-m","rize_mcp.server"]}'
```

List servers:

```bash
claude mcp list
```

In Claude Code, run:

```text
/mcp
```

## Usage Examples

- `get_current_user`
- `get_projects(limit=50)`
- `get_time_entries(from_date="2026-03-06", to_date="2026-03-06")`
- `create_time_entry(project_id="...", description="Code review", duration_minutes=30)`

## Configuration

Environment variables:

- `RIZE_API_KEY` (required)
- `RIZE_ENDPOINT` (optional, default: `https://api.rize.io/api/v1/graphql`)
- `RIZE_HTTP_TIMEOUT_SECONDS` (optional, default: `30`)

## Troubleshooting

### Empty results for `get_time_entries`

- This server prefers `sessions(startTime, endTime)` and falls back to `taskTimeEntries`.
- Verify date range and timezone expectations (date-only values use full UTC day bounds).

### GraphQL schema mismatch errors

- Rize schema can vary by account/features.
- Capture tool output (`attempts` + `schema_variant`) and open an issue.

### Authentication errors

- Confirm API key is active in Rize.
- Confirm `.env` exists and `RIZE_API_KEY` is set.
- Restart Claude after changing env values.

## Security

- `.env` is ignored by git and should never be committed.
- If a key is exposed, rotate it immediately in Rize settings.
- Do not store real API keys in README examples or CLI command history shared publicly.

## Local Development

Run tests:

```bash
uv run pytest
```

Run import smoke test:

```bash
RIZE_API_KEY=dummy uv run python -c "import rize_mcp.server; print('ok')"
```

## Release Checklist

- [ ] no secrets in tracked files
- [ ] tests pass
- [ ] README commands work from a fresh clone
- [ ] Claude MCP registration command uses placeholders, not real keys

## License

MIT. See `LICENSE`.
