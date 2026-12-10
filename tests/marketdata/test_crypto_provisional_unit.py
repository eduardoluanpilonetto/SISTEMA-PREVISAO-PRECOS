"""US-095 (unidade): klines, orçamento de peso com margem de 20% e período padrão."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from market_signals.marketdata.collect_crypto_provisional import (
    WeightBudget,
    parse_klines,
    parse_period,
)
from market_signals.marketdata.collect_equities import ParameterError
from tests.marketdata.binance_fixtures import kline, payload


def test_parse_klines_keeps_source_precision_and_utc_day() -> None:
    [k] = parse_klines(payload([date(2026, 3, 10)], ["81234.56000000"]))
    assert k.open_time == datetime(2026, 3, 10, 0, 0, tzinfo=UTC)
    assert k.close_time == datetime(2026, 3, 10, 23, 59, 59, 999000, tzinfo=UTC)
    assert str(k.close) == "81234.56000000"
    assert k.quote_volume == Decimal("1234.56000000")


def test_parse_klines_refuses_non_midnight_candle_and_bad_payload() -> None:
    row = kline(date(2026, 3, 10), "1")
    row[0] = int(row[0]) + 3_600_000  # type: ignore[call-overload]
    import json

    with pytest.raises(ValueError, match="00:00 UTC"):
        parse_klines(json.dumps([row]).encode())
    with pytest.raises(ValueError, match="inesperada"):
        parse_klines(b'{"code": -1121, "msg": "Invalid symbol."}')


def test_weight_budget_has_20_percent_margin_and_waits() -> None:
    now = {"t": 0.0}
    sleeps: list[float] = []

    def sleep(s: float) -> None:
        sleeps.append(s)
        now["t"] += s

    budget = WeightBudget(limit_per_minute=10, monotonic=lambda: now["t"], sleep=sleep)
    assert budget.allowed == 8
    for _ in range(4):
        budget.acquire(2)
    assert sleeps == []
    budget.acquire(2)  # 5ª requisição passaria de 8: espera a janela de 60 s
    assert sleeps == [60.0]
    with pytest.raises(ValueError):
        budget.acquire(9)


def test_default_period_ends_yesterday_utc() -> None:
    now = datetime(2026, 12, 10, 2, 0, tzinfo=UTC)
    assert parse_period({}, now) == (date(2025, 12, 1), date(2026, 12, 9))
    assert parse_period({"start": "2026-12-01", "end": "2026-12-31"}, now) == (
        date(2026, 12, 1),
        date(2026, 12, 9),
    )
    with pytest.raises(ParameterError):
        parse_period({"start": "x"}, now)
    with pytest.raises(ParameterError):
        parse_period({"start": "2026-12-05", "end": "2026-12-01"}, now)
