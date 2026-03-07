from pathlib import Path

from rize_mcp import config


def test_load_settings_reads_repo_root_env_even_when_cwd_changes(
    monkeypatch,
    tmp_path: Path,
) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    (repo_root / ".env").write_text(
        "RIZE_API_KEY=file-key\n"
        "RIZE_ENDPOINT=https://example.invalid/graphql\n"
        "RIZE_HTTP_TIMEOUT_SECONDS=45\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(config, "REPO_ROOT", repo_root)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("RIZE_API_KEY", raising=False)
    monkeypatch.delenv("RIZE_ENDPOINT", raising=False)
    monkeypatch.delenv("RIZE_HTTP_TIMEOUT_SECONDS", raising=False)

    settings = config.load_settings()

    assert settings.api_key == "file-key"
    assert settings.endpoint == "https://example.invalid/graphql"
    assert settings.timeout_seconds == 45.0


def test_load_settings_prefers_environment_over_repo_root_env(
    monkeypatch,
    tmp_path: Path,
) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    (repo_root / ".env").write_text(
        "RIZE_API_KEY=file-key\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(config, "REPO_ROOT", repo_root)
    monkeypatch.setenv("RIZE_API_KEY", "env-key")

    settings = config.load_settings()

    assert settings.api_key == "env-key"
