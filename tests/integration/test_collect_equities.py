"""US-094: coleta D1 de ações com origem registrada, idempotência, versões e falha parcial."""

import uuid
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
import structlog

from market_signals.jobs.lock import InMemoryLock
from market_signals.jobs.repository import SqlJobRunRepository
from market_signals.jobs.runner import JobContext, JobResult, JobRunner, JobStatus
from market_signals.marketdata.candles import CandleStore
from market_signals.marketdata.collect_equities import collect_equities_d1
from market_signals.marketdata.http import HttpFetcher
from market_signals.universe import load_universe
from tests.conftest import DbHandle
from tests.marketdata.fixtures import cotahist_line, cotahist_zip

pytestmark = pytest.mark.db

TODAY = date(2026, 12, 10)
NOW = datetime(2026, 12, 10, 19, 0, tzinfo=UTC)
LOG = structlog.stdlib.get_logger("test")


def line(day: date, symbol: str, close_c: int, quantity: int = 1000) -> str:
    return cotahist_line(
        day, symbol, open_c=close_c - 10, high_c=close_c + 20, low_c=close_c - 30,
        close_c=close_c, quantity=quantity, volume_c=close_c * quantity,
    )  # fmt: skip


NOV = [
    line(date(2026, 11, 3), "PETR4", 5071, 93496300),
    line(date(2026, 11, 4), "PETR4", 4712),
    line(date(2026, 11, 3), "VALE3", 6025),
    line(date(2026, 11, 4), "VALE3", 6235),
    line(date(2026, 11, 4), "ZZZZ3", 100),  # fora do universo: ignorado
]


def serve(files: dict[str, bytes | int]) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        name = request.url.path.rsplit("/", 1)[-1]
        value = files.get(name, 404)
        if isinstance(value, int):
            return httpx.Response(value)
        return httpx.Response(200, content=value)

    return handler


def run(
    db: DbHandle,
    files: dict[str, bytes | int],
    start: date,
    end: date,
    *,
    refresh: bool = False,
    now: datetime = NOW,
    cache_dir: Path | None = None,
) -> JobResult:
    fetcher = HttpFetcher(
        httpx.Client(transport=httpx.MockTransport(serve(files))), cache_dir,
        sleep=lambda s: None, clock=lambda: now, min_interval_seconds=0,
    )  # fmt: skip
    return collect_equities_d1(
        engine=db.app_engine, universe=load_universe(), fetcher=fetcher, start=start,
        end=end, today=TODAY, refresh=refresh, run_id=None, log=LOG,
    )  # fmt: skip


@pytest.fixture
def db(fresh_db_factory) -> DbHandle:  # type: ignore[no-untyped-def]
    handle: DbHandle = fresh_db_factory()
    return handle


def test_collects_raw_candles_with_source_and_available_at(db: DbHandle) -> None:
    result = run(
        db, {"COTAHIST_M112026.ZIP": cotahist_zip(NOV)}, date(2026, 11, 1), date(2026, 11, 30)
    )
    assert result.failure_message is None
    assert result.items_processed == 4
    assert result.details["new_candles"] == 4
    assert result.details["universe_config_sha256"] == load_universe().config_sha256
    store = CandleStore(db.app_engine)
    petr = store.latest("petrobras_pn", "b3_cotahist")
    assert [c.session_date for c in petr] == [date(2026, 11, 3), date(2026, 11, 4)]  # sem 02/11
    first = petr[0]
    assert (first.open, first.high, first.low, first.close) == (
        Decimal("50.61"), Decimal("50.91"), Decimal("50.41"), Decimal("50.71"),
    )  # fmt: skip
    assert first.volume == Decimal(93496300)
    assert first.source_id == "b3_cotahist" and first.source_symbol == "PETR4"
    assert first.collected_at == NOW
    assert first.available_at == datetime(2026, 11, 4, 3, 0, tzinfo=UTC)
    assert first.available_at_approximate is True
    assert result.details["assets"]["petrobras_pn"]["last_session_date"] == "2026-11-04"
    assert result.details["assets"]["weg_on"] == {
        "status": "ok", "candles_read": 0, "written": 0, "last_session_date": None, "error": None,
    }  # fmt: skip


def test_rerun_has_no_duplicates_and_changed_value_becomes_new_version(db: DbHandle) -> None:
    files: dict[str, bytes | int] = {"COTAHIST_M112026.ZIP": cotahist_zip(NOV)}
    run(db, files, date(2026, 11, 1), date(2026, 11, 30))
    again = run(db, files, date(2026, 11, 1), date(2026, 11, 30))
    assert (again.details["new_candles"], again.details["new_versions"]) == (0, 0)
    assert again.details["unchanged"] == 4
    changed = [line(date(2026, 11, 3), "PETR4", 5075, 93496300), *NOV[1:]]
    later = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
    result = run(
        db, {"COTAHIST_M112026.ZIP": cotahist_zip(changed)}, date(2026, 11, 1),
        date(2026, 11, 30), refresh=True, now=later,
    )  # fmt: skip
    assert result.details["new_versions"] == 1
    versions = CandleStore(db.app_engine).versions("petrobras_pn", "b3_cotahist", date(2026, 11, 3))
    assert [(v.version, v.close) for v in versions] == [
        (1, Decimal("50.71")),
        (2, Decimal("50.75")),
    ]


def test_late_correction_is_not_visible_before_it_was_collected(db: DbHandle) -> None:
    """Achado 1 (M1A): pelo caminho real da coleta, a v2 só aparece a partir da sua coleta."""
    run(db, {"COTAHIST_M112026.ZIP": cotahist_zip(NOV)}, date(2026, 11, 1), date(2026, 11, 30))
    changed = [line(date(2026, 11, 3), "PETR4", 5075, 93496300), *NOV[1:]]
    late = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)  # correção conhecida só em 11/12
    result = run(
        db, {"COTAHIST_M112026.ZIP": cotahist_zip(changed)}, date(2026, 11, 1),
        date(2026, 11, 30), refresh=True, now=late,
    )  # fmt: skip
    assert result.details["new_versions"] == 1
    store = CandleStore(db.app_engine)
    v1, v2 = store.versions("petrobras_pn", "b3_cotahist", date(2026, 11, 3))
    assert (
        v1.available_at == datetime(2026, 11, 4, 3, 0, tzinfo=UTC) and v1.available_at_approximate
    )
    assert v2.available_at == late == v2.collected_at
    assert v2.available_at_approximate is False

    def close_on(as_of: datetime) -> tuple[int, Decimal]:
        [c] = [
            x for x in store.as_of("petrobras_pn", "b3_cotahist", as_of)
            if x.session_date == date(2026, 11, 3)
        ]  # fmt: skip
        return c.version, c.close

    assert close_on(datetime(2026, 11, 5, 12, 0, tzinfo=UTC)) == (1, Decimal("50.71"))
    assert close_on(late - timedelta(seconds=1)) == (1, Decimal("50.71"))
    assert close_on(late) == (2, Decimal("50.75"))


def test_same_day_collection_uses_real_time(db: DbHandle) -> None:
    today_line = line(date(2026, 12, 10), "PETR4", 4100)
    evening = datetime(2026, 12, 11, 0, 30, tzinfo=UTC)  # 21:30 de 10/12 em Brasília
    run(db, {"COTAHIST_D10122026.ZIP": cotahist_zip([today_line])}, TODAY, TODAY, now=evening)
    [candle] = CandleStore(db.app_engine).as_of("petrobras_pn", "b3_cotahist", evening)
    assert candle.available_at == evening and candle.available_at_approximate is False


def test_unpublished_daily_file_is_not_a_failure(db: DbHandle) -> None:
    result = run(db, {}, date(2026, 12, 9), date(2026, 12, 10))
    assert result.failure_message is None
    assert result.details["files_not_published"] == [
        "COTAHIST_D09122026.ZIP",
        "COTAHIST_D10122026.ZIP",
    ]


def test_missing_monthly_falls_back_to_annual(db: DbHandle) -> None:
    result = run(
        db, {"COTAHIST_A2026.ZIP": cotahist_zip(NOV)}, date(2026, 10, 1), date(2026, 11, 30)
    )
    assert result.details["files_read"] == ["COTAHIST_A2026.ZIP"]  # anual lido uma vez só
    assert result.details["new_candles"] == 4


def test_source_failure_keeps_successful_files_and_is_recorded(db: DbHandle) -> None:
    files: dict[str, bytes | int] = {
        "COTAHIST_M102026.ZIP": 503,
        "COTAHIST_M112026.ZIP": cotahist_zip(NOV),
    }

    def job(ctx: JobContext) -> JobResult:
        return run(db, files, date(2026, 10, 1), date(2026, 11, 30))

    runner = JobRunner(InMemoryLock(), SqlJobRunRepository(db.app_engine), engine=db.app_engine)
    outcome = runner.run("marketdata.equities_d1", job)
    assert outcome.status is JobStatus.FAILED
    record = SqlJobRunRepository(db.app_engine).get(outcome.run_id or uuid.uuid4())
    assert record is not None
    assert record.status == "failed" and record.error_type == "PartialFailure"
    assert "COTAHIST_M102026.ZIP" in (record.error_message or "")
    assert "petrobras_pn" in (record.error_message or "")
    assert record.items_processed == 4
    details = record.details or {}
    assert details["new_candles"] == 4 and details["new_versions"] == 0
    assert details["failed_files"][0]["file"] == "COTAHIST_M102026.ZIP"
    assert len(details["failed_assets"]) == 15
    assert details["assets"]["petrobras_pn"]["status"] == "failed"
    assert details["universe_config_sha256"] == load_universe().config_sha256
    assert len(CandleStore(db.app_engine).latest("vale_on", "b3_cotahist")) == 2


def test_html_with_status_200_is_not_cached_and_next_run_recovers(
    db: DbHandle, tmp_path: Path
) -> None:
    """Achado 2 (M1A): página de manutenção com 200 não vai para o cache nem aborta o job."""
    files: dict[str, bytes | int] = {
        "COTAHIST_M102026.ZIP": b"<html>manutencao</html>",
        "COTAHIST_M112026.ZIP": cotahist_zip(NOV),
    }
    first = run(db, files, date(2026, 10, 1), date(2026, 11, 30), cache_dir=tmp_path)
    assert [f["file"] for f in first.details["failed_files"]] == ["COTAHIST_M102026.ZIP"]
    assert "não é um ZIP válido" in first.details["failed_files"][0]["error"]
    assert first.details["new_candles"] == 4  # o outro arquivo foi gravado
    assert first.failure_message is not None
    assert not (tmp_path / "COTAHIST_M102026.ZIP").exists()
    october = [line(date(2026, 10, 30), "PETR4", 4900)]
    files["COTAHIST_M102026.ZIP"] = cotahist_zip(october)
    second = run(db, files, date(2026, 10, 1), date(2026, 11, 30), cache_dir=tmp_path)
    assert second.failure_message is None
    assert second.details["files_from_cache"] == ["COTAHIST_M112026.ZIP"]
    assert second.details["new_candles"] == 1


def test_unreadable_file_content_is_recorded_without_aborting(db: DbHandle) -> None:
    """Achado 2 (M1A): FATCOT inválido dentro do ZIP vira falha do arquivo, não do job todo."""
    bad = cotahist_line(
        date(2026, 10, 30), "PETR4", open_c=1, high_c=1, low_c=1, close_c=1, quantity=1,
        volume_c=1, fatcot=0,
    )  # fmt: skip
    files: dict[str, bytes | int] = {
        "COTAHIST_M102026.ZIP": cotahist_zip([bad]),
        "COTAHIST_M112026.ZIP": cotahist_zip(NOV),
    }
    result = run(db, files, date(2026, 10, 1), date(2026, 11, 30))
    [failed] = result.details["failed_files"]
    assert failed["file"] == "COTAHIST_M102026.ZIP" and "FATCOT" in failed["error"]
    assert result.details["new_candles"] == 4
    assert "petrobras_pn" in result.details["failed_assets"]
