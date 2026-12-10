"""Leitura da interface no PostgreSQL real (US-096 a US-098)."""

import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import text

from market_signals.marketdata.candles import CandleInput, CandleStore, DayBasis
from market_signals.web.read_model import SqlReader
from tests.conftest import DbHandle

pytestmark = pytest.mark.db


def candle(asset: str, day: date, close: str, at: datetime) -> CandleInput:
    value = Decimal(close)
    return CandleInput(
        asset_id=asset, source_id="b3_cotahist", session_date=day,
        day_basis=DayBasis.B3_SESSION, source_symbol="PETR4", quote_currency="BRL",
        open=value, high=value, low=value, close=value, volume=Decimal(1), quote_volume=None,
        available_at=at, available_at_approximate=True, collected_at=at,
    )  # fmt: skip


@pytest.fixture
def db(fresh_db_factory) -> DbHandle:  # type: ignore[no-untyped-def]
    handle: DbHandle = fresh_db_factory()
    return handle


def test_empty_database(db: DbHandle) -> None:
    reader = SqlReader(db.app_engine, {})
    assert reader.last_data_update() is None
    assert reader.last_candles("petrobras_pn", "b3_cotahist", 2) == []
    assert reader.latest_run_per_job() == {}
    assert reader.job_runs(job_name=None, status=None, page=1, page_size=10).total == 0


def test_last_candles_use_current_version_of_each_day(db: DbHandle) -> None:
    store = CandleStore(db.app_engine)
    t = datetime(2026, 11, 10, tzinfo=UTC)
    store.write([candle("a", date(2026, 11, d), f"{d}.00", t) for d in (3, 4, 5)])
    store.write([candle("a", date(2026, 11, 5), "99.00", t + timedelta(days=1))])  # correção
    reader = SqlReader(db.app_engine, {"b3_cotahist": "B3"})
    last_two = reader.last_candles("a", "b3_cotahist", 2)
    assert [(c.session_date, c.close, c.version) for c in last_two] == [
        (date(2026, 11, 5), Decimal("99.00"), 2),
        (date(2026, 11, 4), Decimal("4.00"), 1),
    ]
    update = reader.last_data_update()
    assert update is not None
    assert update.collected_at == t + timedelta(days=1)
    assert update.source_names == ("B3",)
    assert [c.session_date.day for c in reader.all_candles("a", "b3_cotahist")] == [3, 4, 5]


def test_job_runs_filter_and_pagination(db: DbHandle) -> None:
    base = datetime(2026, 12, 1, tzinfo=UTC)
    with db.app_engine.begin() as conn:
        for i in range(5):
            status = "failed" if i == 4 else "succeeded"
            conn.execute(
                text(
                    "INSERT INTO job_runs (run_id, job_name, status, started_at, finished_at, "
                    "duration_ms, items_processed, runtime, details) VALUES (:id, :j, :s, :st, "
                    ":fi, 1000, 1, '{}', '{\"new_candles\": 1}')"
                ),
                {
                    "id": uuid.uuid4(), "j": "job.a" if i % 2 == 0 else "job.b", "s": status,
                    "st": base + timedelta(hours=i), "fi": base + timedelta(hours=i, seconds=1),
                },
            )  # fmt: skip
        conn.execute(
            text(
                "INSERT INTO job_runs (run_id, job_name, status, started_at, runtime) "
                "VALUES (:id, 'job.c', 'running', :st, '{}')"
            ),
            {"id": uuid.uuid4(), "st": base},
        )
    reader = SqlReader(db.app_engine, {})
    assert reader.job_names() == ["job.a", "job.b", "job.c"]
    latest = reader.latest_run_per_job()
    assert latest["job.a"].status == "failed"
    assert latest["job.a"].details == {"new_candles": 1}
    assert latest["job.c"].status == "running" and latest["job.c"].finished_at is None
    page1 = reader.job_runs(job_name=None, status=None, page=1, page_size=4)
    assert page1.total == 6 and page1.pages == 2 and len(page1.runs) == 4
    assert page1.runs[0].started_at == base + timedelta(hours=4)
    page2 = reader.job_runs(job_name=None, status=None, page=2, page_size=4)
    assert len(page2.runs) == 2
    only_a = reader.job_runs(job_name="job.a", status="succeeded", page=1, page_size=10)
    assert only_a.total == 2
