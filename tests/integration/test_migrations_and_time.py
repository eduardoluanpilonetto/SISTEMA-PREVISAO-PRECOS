"""Migrações, schema e regras de tempo no PostgreSQL real."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import create_engine, inspect, text

from market_signals.db.engine import normalize_url
from market_signals.db.migrate import downgrade_base, upgrade_head
from market_signals.db.schema import job_runs, metadata
from tests.conftest import DbHandle

pytestmark = pytest.mark.db


def _head_revision() -> str:
    from alembic.script import ScriptDirectory

    from market_signals.db.migrate import alembic_config

    head = ScriptDirectory.from_config(alembic_config("sinais_app")).get_current_head()
    assert head is not None
    return head


def test_upgrade_creates_job_runs_and_records_revision(migrated_db: DbHandle) -> None:
    with migrated_db.owner_engine.connect() as conn:
        version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert version == _head_revision()
    assert "job_runs" in inspect(migrated_db.owner_engine).get_table_names()


def test_schema_module_mirrors_migrations(migrated_db: DbHandle) -> None:
    inspector = inspect(migrated_db.owner_engine)
    assert set(metadata.tables) <= set(inspector.get_table_names())
    for name, table in metadata.tables.items():
        db_columns = {c["name"] for c in inspector.get_columns(name)}
        assert db_columns == {c.name for c in table.columns}, name
    assert {c.name for c in job_runs.columns} <= {
        c["name"] for c in inspector.get_columns("job_runs")
    }


def test_no_timestamp_without_time_zone_columns(migrated_db: DbHandle) -> None:
    """Guarda permanente (RNF-006): nenhuma coluna de instante pode ser 'timestamp' sem fuso."""
    with migrated_db.owner_engine.connect() as conn:
        naive = conn.execute(
            text(
                "SELECT table_name, column_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND data_type = 'timestamp without time zone'"
            )
        ).all()
    assert naive == []


def test_timestamps_round_trip_as_utc(migrated_db: DbHandle) -> None:
    brt_value = datetime(2026, 12, 9, 21, 40, tzinfo=ZoneInfo("America/Sao_Paulo"))
    with migrated_db.app_engine.begin() as conn:
        conn.execute(
            job_runs.insert().values(
                run_id="00000000-0000-0000-0000-000000000001",
                job_name="tz_test",
                status="succeeded",
                started_at=brt_value,
                finished_at=brt_value + timedelta(seconds=1),
                duration_ms=1000,
                items_processed=0,
                runtime={},
            )
        )
        row = conn.execute(job_runs.select().where(job_runs.c.job_name == "tz_test")).one()
        session_tz = conn.execute(text("SHOW TimeZone")).scalar_one()
    assert session_tz == "UTC"
    assert row.started_at == datetime(2026, 12, 10, 0, 40, tzinfo=UTC)
    assert row.started_at.tzinfo is UTC
    assert row.finished_at.tzinfo is UTC


def test_timestamps_are_utc_even_if_server_session_uses_another_zone(
    migrated_db: DbHandle,
) -> None:
    """Mesmo uma conexão crua com TimeZone=America/Sao_Paulo lê o mesmo instante."""
    raw = create_engine(
        normalize_url(migrated_db.app_url),
        connect_args={"options": "-c timezone=America/Sao_Paulo"},
    )
    try:
        with raw.connect() as conn:
            value = conn.execute(
                text("SELECT started_at FROM job_runs WHERE job_name = 'tz_test'")
            ).scalar_one()
    finally:
        raw.dispose()
    assert value.utcoffset() == timedelta(hours=-3)
    assert value == datetime(2026, 12, 10, 0, 40, tzinfo=UTC)


def test_downgrade_and_upgrade_round_trip(fresh_db_factory) -> None:  # type: ignore[no-untyped-def]
    db = fresh_db_factory()
    downgrade_base(db.owner_engine, db.app_role)
    assert "job_runs" not in inspect(db.owner_engine).get_table_names()
    upgrade_head(db.owner_engine, db.app_role)
    assert "job_runs" in inspect(db.owner_engine).get_table_names()


def test_migration_fails_clearly_when_app_role_is_missing(fresh_db_factory) -> None:  # type: ignore[no-untyped-def]
    db = fresh_db_factory(migrate=False)
    with pytest.raises(Exception, match="papel_inexistente"):
        upgrade_head(db.owner_engine, "papel_inexistente")


def test_naive_datetime_is_rejected_even_in_raw_sql(migrated_db: DbHandle) -> None:
    """Achado 8: o adaptador psycopg recusa datetime sem fuso em qualquer caminho de escrita."""
    from datetime import datetime as dt

    from market_signals.timeutils import NaiveDatetimeError

    naive = dt(2026, 12, 10, 18, 30)  # noqa: DTZ001 - caso de teste intencional
    with pytest.raises(NaiveDatetimeError):
        with migrated_db.app_engine.connect() as conn:
            conn.execute(text("SELECT CAST(:t AS timestamptz)"), {"t": naive})
    with migrated_db.app_engine.connect() as conn:
        aware = conn.execute(
            text("SELECT CAST(:t AS timestamptz)"), {"t": naive.replace(tzinfo=UTC)}
        ).scalar_one()
    assert aware == datetime(2026, 12, 10, 18, 30, tzinfo=UTC)
