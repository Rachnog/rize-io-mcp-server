# Contributing

Thanks for contributing to this project.

## Development Setup

```bash
uv sync --extra dev
cp .env.example .env
```

Set `RIZE_API_KEY` in `.env` if you plan to run integration-style checks.

## Run Checks

```bash
uv run pytest
RIZE_API_KEY=dummy uv run python -c "import rize_mcp.server; print('ok')"
```

## Pull Requests

- keep changes focused and small
- include/update tests for behavioral changes
- update README when user-facing behavior changes
- never include secrets in commits, issues, or PR descriptions

## Commit Hygiene

- do not commit `.env`
- avoid machine-specific absolute paths in docs
- prefer stable, backward-compatible output shapes in MCP tools
