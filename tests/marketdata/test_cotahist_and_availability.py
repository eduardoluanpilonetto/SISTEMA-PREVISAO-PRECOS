"""US-094: leitura do COTAHIST, plano de arquivos e convenção de available_at (ADR-006)."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from market_signals.marketdata import b3_cotahist as b3
from market_signals.marketdata.availability import approximate_available_at, available_at_for
from market_signals.marketdata.candles import DayBasis
from market_signals.marketdata.collect_equities import ParameterError, default_start, parse_period
from tests.marketdata.fixtures import cotahist_line, cotahist_zip

D = date(2026, 11, 3)


def test_parse_line_reads_raw_prices_in_source_precision() -> None:
    line = cotahist_line(
        D, "PETR4", open_c=4980, high_c=5102, low_c=4950, close_c=5071,
        quantity=93496300, volume_c=471234567890,
    )  # fmt: skip
    record = b3.parse_line(line)
    assert record is not None
    assert record.session_date == D
    assert record.symbol == "PETR4"
    assert (record.open, record.high, record.low, record.close) == (
        Decimal("49.80"), Decimal("51.02"), Decimal("49.50"), Decimal("50.71"),
    )  # fmt: skip
    assert record.quantity == Decimal(93496300)
    assert record.financial_volume == Decimal("4712345678.90")


def test_parse_line_divides_by_quotation_factor() -> None:
    line = cotahist_line(
        D, "XPTO3", open_c=150000, high_c=150000, low_c=150000, close_c=150000,
        quantity=1, volume_c=150000, fatcot=1000,
    )  # fmt: skip
    record = b3.parse_line(line)
    assert record is not None and record.close == Decimal("1.5")


@pytest.mark.parametrize(("codbdi", "tpmerc"), [("96", "010"), ("02", "020"), ("12", "010")])
def test_parse_line_ignores_odd_lot_and_other_markets(codbdi: str, tpmerc: str) -> None:
    line = cotahist_line(
        D, "PETR4", open_c=1, high_c=1, low_c=1, close_c=1, quantity=1, volume_c=1,
        codbdi=codbdi, tpmerc=tpmerc,
    )  # fmt: skip
    assert b3.parse_line(line) is None


def test_read_records_filters_symbol_and_period() -> None:
    def ln(day: date, sym: str, close: int) -> str:
        return cotahist_line(
            day, sym, open_c=close, high_c=close, low_c=close, close_c=close,
            quantity=10, volume_c=close * 10,
        )  # fmt: skip

    payload = cotahist_zip(
        [ln(date(2026, 11, 3), "PETR4", 100), ln(date(2026, 11, 4), "PETR4", 101),
         ln(date(2026, 11, 4), "OUTR3", 999), ln(date(2026, 11, 5), "PETR4", 102)]
    )  # fmt: skip
    records = list(
        b3.read_records(payload, lambda s, d: s == "PETR4", date(2026, 11, 4), date(2026, 11, 5))
    )
    assert [(r.session_date, r.close) for r in records] == [
        (date(2026, 11, 4), Decimal("1.01")),
        (date(2026, 11, 5), Decimal("1.02")),
    ]


def test_plan_uses_monthly_for_closed_months_and_daily_for_current_month() -> None:
    today = date(2026, 12, 10)
    names = [f.name for f in b3.plan_files(date(2026, 10, 15), date(2026, 12, 10), today)]
    assert names == [
        "COTAHIST_M102026.ZIP",
        "COTAHIST_M112026.ZIP",
        "COTAHIST_D01122026.ZIP",
        "COTAHIST_D02122026.ZIP",
        "COTAHIST_D03122026.ZIP",
        "COTAHIST_D04122026.ZIP",
        "COTAHIST_D07122026.ZIP",  # fim de semana 05-06 pulado
        "COTAHIST_D08122026.ZIP",
        "COTAHIST_D09122026.ZIP",
        "COTAHIST_D10122026.ZIP",
    ]


def test_plan_uses_annual_before_2024_and_never_the_future() -> None:
    plan = b3.plan_files(date(2022, 6, 1), date(2027, 1, 1), date(2024, 2, 2))
    names = [f.name for f in plan]
    assert names[:2] == ["COTAHIST_A2022.ZIP", "COTAHIST_A2023.ZIP"]
    assert names[2] == "COTAHIST_M012024.ZIP"
    assert names[-1] == "COTAHIST_D02022024.ZIP"
    assert b3.plan_files(date(2026, 1, 2), date(2026, 1, 1), date(2026, 1, 5)) == []
    assert b3.annual_fallback(plan[2]).name == "COTAHIST_A2024.ZIP"
    assert not b3.annual_fallback(plan[2]).is_final


# --- available_at (RN-006) ---


def test_equity_collected_same_day_uses_real_collection_time() -> None:
    collected = datetime(2026, 12, 9, 23, 30, tzinfo=UTC)  # 20:30 em Brasília, mesmo dia
    assert available_at_for(date(2026, 12, 9), DayBasis.B3_SESSION, collected) == (
        collected,
        False,
    )


def test_equity_collected_later_uses_approximate_convention() -> None:
    collected = datetime(2026, 12, 10, 19, 0, tzinfo=UTC)
    value, approximate = available_at_for(date(2026, 12, 9), DayBasis.B3_SESSION, collected)
    assert value == datetime(2026, 12, 10, 3, 0, tzinfo=UTC)  # 00:00 de Brasília em 10/12
    assert approximate is True


def test_crypto_convention() -> None:
    day = date(2026, 3, 10)
    assert approximate_available_at(day, DayBasis.UTC_DAY) == datetime(
        2026, 3, 11, 0, 5, tzinfo=UTC
    )
    next_day = datetime(2026, 3, 11, 0, 2, tzinfo=UTC)
    assert available_at_for(day, DayBasis.UTC_DAY, next_day) == (next_day, False)
    much_later = datetime(2026, 12, 10, tzinfo=UTC)
    assert available_at_for(day, DayBasis.UTC_DAY, much_later) == (
        datetime(2026, 3, 11, 0, 5, tzinfo=UTC),
        True,
    )


def test_available_at_is_never_after_collection() -> None:
    # Coletado no dia seguinte às 00:01 UTC (21:01 de Brasília do próprio pregão? não: dia 10)
    collected = datetime(2026, 12, 10, 2, 59, tzinfo=UTC)  # 23:59 de 09/12 em Brasília
    value, approximate = available_at_for(date(2026, 12, 8), DayBasis.B3_SESSION, collected)
    assert value <= collected and approximate


# --- parâmetros ---


def test_default_period_is_twelve_months() -> None:
    assert default_start(date(2026, 12, 10)) == date(2025, 12, 1)
    assert default_start(date(2026, 3, 1), months=3) == date(2025, 12, 1)
    today = date(2026, 12, 10)
    assert parse_period({}, today) == (date(2025, 12, 1), today, False)
    assert parse_period({"start": "2026-01-02", "end": "2027-01-01", "refresh": "true"}, today) == (
        date(2026, 1, 2),
        today,
        True,
    )


@pytest.mark.parametrize(
    "params",
    [{"start": "02/01/2026"}, {"refresh": "talvez"}, {"start": "2026-12-01", "end": "2026-11-01"}],
)
def test_invalid_parameters_are_refused(params: dict[str, str]) -> None:
    with pytest.raises(ParameterError):
        parse_period(params, date(2026, 12, 10))
