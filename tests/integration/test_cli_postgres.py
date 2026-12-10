"""Fluxo do README pela CLI: migrar o banco e executar o job de exemplo."""

from pathlib import Path

import pytest
from sqlalchemy import inspect, text

from market_signals import cli
from market_signals.config import get_settings
from tests.conftest import DbHandle, read_log_records

pytestmark = pytest.mark.db


@pytest.fixture
def cli_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("SINAIS_LOG_DIR", str(tmp_path / "logs"))
    get_settings.cache_clear()
    yield tmp_path
    get_settings.cache_clear()


def test_cli_upgrade_then_run_example_job(
    fresh_db_factory,
    monkeypatch: pytest.MonkeyPatch,
    cli_env: Path,  # type: ignore[no-untyped-def]
) -> None:
    db: DbHandle = fresh_db_factory(migrate=False)
    monkeypatch.setenv("SINAIS_MIGRATIONS_DATABASE_URL", db.owner_url)
    monkeypatch.setenv("SINAIS_DATABASE_URL", db.app_url)
    monkeypatch.setenv("SINAIS_APP_DB_ROLE", db.app_role)

    assert cli.main(["db", "upgrade"]) == cli.EXIT_OK
    assert "job_runs" in inspect(db.owner_engine).get_table_names()

    assert cli.main(["jobs", "run", "example.heartbeat", "--param", "items=5"]) == cli.EXIT_OK
    with db.app_engine.connect() as conn:
        row = conn.execute(text("SELECT status, items_processed FROM job_runs")).one()
    assert tuple(row) == ("succeeded", 5)
    events = [r["event"] for r in read_log_records(cli_env / "logs")]
    assert "db_upgraded" in events and "job_finished" in events

    # Job que falha devolve código de saída 1.
    assert cli.main(["jobs", "run", "example.heartbeat", "--param", "items=-1"]) == cli.EXIT_FAILED


def test_cli_reports_database_error_when_not_migrated(
    fresh_db_factory,
    monkeypatch: pytest.MonkeyPatch,
    cli_env: Path,  # type: ignore[no-untyped-def]
) -> None:
    db: DbHandle = fresh_db_factory(migrate=False)
    monkeypatch.setenv("SINAIS_DATABASE_URL", db.app_url)
    assert cli.main(["jobs", "run", "example.heartbeat"]) == cli.EXIT_FAILED
    events = [r["event"] for r in read_log_records(cli_env / "logs")]
    assert "database_error" in events
