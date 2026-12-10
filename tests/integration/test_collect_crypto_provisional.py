"""US-095: BTC/ETH provisórios, dia UTC, só candles fechados, sem duplicidade, fora dos sinais."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import httpx
import pytest
import structlog

from market_signals.marketdata.candles import CandleStore, DayBasis, utc_day_interval
from market_signals.marketdata.collect_crypto_provisional import (
    WeightBudget,
    collect_crypto_provisional,
)
from market_signals.marketdata.http import HttpFetcher
from market_signals.universe import AssetRole, load_universe
from tests.conftest import DbHandle
from tests.marketdata.binance_fixtures import days_from, payload

pytestmark = pytest.mark.db

NOW = datetime(2026, 3, 12, 10, 0, tzinfo=UTC)


def run(db: DbHandle, handler, now: datetime = NOW):  # type: ignore[no-untyped-def]
    fetcher = HttpFetcher(
        httpx.Client(transport=httpx.MockTransport(handler)), None,
        sleep=lambda s: None, clock=lambda: now, min_interval_seconds=0,
    )  # fmt: skip
    return collect_crypto_provisional(
        engine=db.app_engine, universe=load_universe(), fetcher=fetcher,
        budget=WeightBudget(sleep=lambda s: None), start=date(2026, 3, 9), end=date(2026, 3, 12),
        run_id=None, log=structlog.stdlib.get_logger("t"), clock=lambda: now,
    )  # fmt: skip


def handler_for(closes: dict[str, list[str]]):  # type: ignore[no-untyped-def]
    def handler(request: httpx.Request) -> httpx.Response:
        symbol = request.url.params["symbol"]
        assert request.url.params["interval"] == "1d"
        values = closes[symbol]
        return httpx.Response(
            200, content=payload(days_from(date(2026, 3, 9), len(values)), values)
        )

    return handler


@pytest.fixture
def db(fresh_db_factory) -> DbHandle:  # type: ignore[no-untyped-def]
    handle: DbHandle = fresh_db_factory()
    return handle


def test_btc_eth_are_visualization_assets_outside_any_signal_list() -> None:
    universe = load_universe()
    ids = {"bitcoin_usdt_provisional", "ether_usdt_provisional"}
    assert {a.id for a in universe.visualization_assets()} == ids
    assert all(universe.asset(i).role is AssetRole.VISUALIZATION for i in ids)
    signal_ids = {a.id for a in universe.signal_assets(date(2026, 12, 10))}
    assert not ids & signal_ids
    assert not ids & {a.id for a in universe.active_equities(date(2026, 12, 10))}
    source = universe.source("binance_spot_public")
    assert source.provisional
    assert source.provisional_note == (
        "fonte provisória — exchange de referência ainda não definida (Q-17)"
    )


def test_collects_only_closed_utc_candles_without_duplicates(db: DbHandle) -> None:
    closes = {
        "BTCUSDT": ["80000.00000000", "81234.56000000", "82000.10000000", "83000.00000000"],
        "ETHUSDT": ["2000.00000000", "2010.00000000", "2020.00000000", "2030.00000000"],
    }
    result = run(db, handler_for(closes))
    assert result.failure_message is None
    # 4 dias por par; o de 12/03 ainda está em formação às 10:00 UTC de 12/03.
    assert result.details["new_candles"] == 6
    assert result.details["skipped_open"] == 2
    store = CandleStore(db.app_engine)
    btc = store.as_of("bitcoin_usdt_provisional", "binance_spot_public", NOW)
    assert [c.session_date for c in btc] == [date(2026, 3, 9), date(2026, 3, 10), date(2026, 3, 11)]
    mar10 = btc[1]
    assert mar10.day_basis is DayBasis.UTC_DAY
    assert utc_day_interval(mar10.session_date) == (
        datetime(2026, 3, 10, 0, 0, 0, tzinfo=UTC),
        datetime(2026, 3, 10, 23, 59, 59, tzinfo=UTC),
    )
    assert str(mar10.close) == "81234.56000000"
    assert mar10.quote_currency == "USDT" and mar10.source_symbol == "BTCUSDT"
    assert mar10.available_at == datetime(2026, 3, 11, 0, 5, tzinfo=UTC)
    assert mar10.available_at_approximate is True
    mar11 = btc[2]
    assert mar11.available_at == NOW and mar11.available_at_approximate is False

    again = run(db, handler_for(closes))
    assert (again.details["new_candles"], again.details["new_versions"]) == (0, 0)
    assert again.details["unchanged"] == 6


def test_source_failure_is_recorded_per_asset(db: DbHandle) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.params["symbol"] == "ETHUSDT":
            return httpx.Response(503)
        return httpx.Response(200, content=payload([date(2026, 3, 9)], ["80000.00"]))

    result = run(db, handler)
    assert result.details["failed_assets"] == ["ether_usdt_provisional"]
    assert result.details["assets"]["bitcoin_usdt_provisional"]["status"] == "ok"
    assert "ether_usdt_provisional" in (result.failure_message or "")
    btc = CandleStore(db.app_engine).as_of("bitcoin_usdt_provisional", "binance_spot_public", NOW)
    assert [c.close for c in btc] == [Decimal("80000.00")]


def test_late_crypto_correction_is_not_backdated(db: DbHandle) -> None:
    """Achado 1 (M1A) na série cripto: correção coletada dias depois não é retroativa."""
    closes = {"BTCUSDT": ["80000.00", "81000.00"], "ETHUSDT": ["2000.00", "2010.00"]}
    run(db, handler_for(closes))
    later = datetime(2026, 3, 20, 9, 0, tzinfo=UTC)
    fixed = {"BTCUSDT": ["80000.00", "81500.00"], "ETHUSDT": ["2000.00", "2010.00"]}
    result = run(db, handler_for(fixed), now=later)
    assert result.details["new_versions"] == 1
    store = CandleStore(db.app_engine)
    v1, v2 = store.versions("bitcoin_usdt_provisional", "binance_spot_public", date(2026, 3, 10))
    assert v1.available_at == datetime(2026, 3, 11, 0, 5, tzinfo=UTC)
    assert (v2.available_at, v2.available_at_approximate) == (later, False)
    before = store.as_of(
        "bitcoin_usdt_provisional", "binance_spot_public", later - timedelta(hours=1)
    )
    assert [c.close for c in before if c.session_date == date(2026, 3, 10)] == [Decimal("81000.00")]
