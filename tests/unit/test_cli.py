import pytest

from market_signals import cli
from market_signals.config import get_settings


@pytest.fixture(autouse=True)
def _isolated_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: object) -> object:
    monkeypatch.chdir(str(tmp_path))  # sem .env do desenvolvedor
    monkeypatch.delenv("SINAIS_DATABASE_URL", raising=False)
    monkeypatch.delenv("SINAIS_MIGRATIONS_DATABASE_URL", raising=False)
    monkeypatch.setenv("SINAIS_LOG_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_jobs_list(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["jobs", "list"]) == cli.EXIT_OK
    assert "example.heartbeat" in capsys.readouterr().out


def test_run_without_database_url_is_usage_error() -> None:
    assert cli.main(["jobs", "run", "example.heartbeat"]) == cli.EXIT_USAGE


def test_db_upgrade_without_url_is_usage_error() -> None:
    assert cli.main(["db", "upgrade"]) == cli.EXIT_USAGE


def test_unknown_job_is_usage_error() -> None:
    assert cli.main(["jobs", "run", "nao.existe"]) == cli.EXIT_USAGE


def test_parse_params() -> None:
    assert cli._parse_params(["items=5", "x=a=b"]) == {"items": "5", "x": "a=b"}
    with pytest.raises(ValueError):
        cli._parse_params(["semvalor"])
    with pytest.raises(ValueError):
        cli._parse_params(["=1"])


def test_unreachable_database_fails_without_leaking_password(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Porta 1 em localhost: nada escuta; timeout curto para o teste ser rápido.
    monkeypatch.setattr("market_signals.db.engine.CONNECT_TIMEOUT_SECONDS", 2)
    monkeypatch.setenv(
        "SINAIS_DATABASE_URL",
        "postgresql://u:senha-que-nao-pode-vazar@127.0.0.1:1/x",  # pragma: allowlist secret
    )
    get_settings.cache_clear()
    assert cli.main(["jobs", "run", "example.heartbeat"]) == cli.EXIT_FAILED
    captured = capsys.readouterr()
    assert "database_unavailable" in captured.err
    assert "senha-que-nao-pode-vazar" not in captured.err + captured.out
