from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from market_signals.config import ConfigurationError, Settings, require_secret
from market_signals.db.engine import normalize_url
from market_signals.db.immutability import append_only_ddl, check_identifier


def test_settings_read_prefixed_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SINAIS_DATABASE_URL", "postgresql://u:p@localhost/db")
    monkeypatch.setenv("SINAIS_LOG_DIR", "outro/dir")
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert settings.database_url is not None
    assert settings.database_url.get_secret_value() == "postgresql://u:p@localhost/db"
    assert settings.log_dir == Path("outro/dir")
    assert settings.app_db_role == "sinais_app"


def test_secret_is_not_exposed_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_url = "postgresql://u:supersecreta@localhost/db"  # pragma: allowlist secret
    monkeypatch.setenv("SINAIS_DATABASE_URL", fake_url)
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    assert "supersecreta" not in repr(settings)


def test_invalid_role_name_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SINAIS_APP_DB_ROLE", "app; DROP TABLE x")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)  # type: ignore[call-arg]


@pytest.mark.parametrize("value", [None, SecretStr("")])
def test_require_secret_fails_with_clear_message(value: SecretStr | None) -> None:
    with pytest.raises(ConfigurationError, match="SINAIS_DATABASE_URL"):
        require_secret(value, "SINAIS_DATABASE_URL")


def test_require_secret_returns_value() -> None:
    assert require_secret(SecretStr("x"), "X") == "x"


@pytest.mark.parametrize(
    "url",
    ["postgresql://u:p@h:5432/d", "postgres://u:p@h:5432/d", "postgresql+psycopg://u:p@h:5432/d"],
)
def test_normalize_url_uses_psycopg(url: str) -> None:
    assert normalize_url(url) == "postgresql+psycopg://u:p@h:5432/d"


def test_normalize_url_rejects_other_databases() -> None:
    with pytest.raises(ConfigurationError, match="PostgreSQL"):
        normalize_url("sqlite:///x.db")


def test_append_only_ddl_revokes_and_adds_triggers() -> None:
    ddl = append_only_ddl("signals", "sinais_app")
    assert ddl[0] == "REVOKE UPDATE, DELETE, TRUNCATE ON signals FROM sinais_app"
    assert ddl[1] == "GRANT SELECT, INSERT ON signals TO sinais_app"
    assert "BEFORE UPDATE OR DELETE ON signals" in ddl[2]
    assert "BEFORE TRUNCATE ON signals" in ddl[3]


@pytest.mark.parametrize("name", ["", "Signals", "a-b", "x; drop", "1abc", "a" * 64])
def test_check_identifier_rejects_unsafe_names(name: str) -> None:
    with pytest.raises(ValueError):
        check_identifier(name)
