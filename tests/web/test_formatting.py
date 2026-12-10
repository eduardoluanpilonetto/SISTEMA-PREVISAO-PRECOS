"""Formatação pt-BR e horário de Brasília (RNF-006, RNF-012)."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from market_signals.timeutils import NaiveDatetimeError
from market_signals.web import formatting as f


def test_crypto_time_shows_brasilia_and_utc() -> None:
    """RNF-006: sinal de cripto às 00:40 UTC => 21:40 do dia anterior em BRT e 00:40 UTC."""
    value = datetime(2026, 3, 11, 0, 40, tzinfo=UTC)
    assert f.format_datetime(value, with_utc=True) == (
        "10/03/2026 21:40 (Brasília) · 11/03/2026 00:40 UTC"
    )


def test_naive_datetime_is_refused() -> None:
    with pytest.raises(NaiveDatetimeError):
        f.format_datetime(datetime(2026, 1, 1))  # noqa: DTZ001 - teste da recusa


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("1234.5"), "1.234,50"),
        (Decimal("47.12"), "47,12"),
        (Decimal("47427.88000000"), "47.427,88"),
        (Decimal("0.12345678"), "0,12345678"),
        (Decimal("10"), "10,00"),
    ],
)
def test_price_keeps_source_precision_with_ptbr_separators(value: Decimal, expected: str) -> None:
    assert f.format_price(value) == expected


def test_percent_has_explicit_sign() -> None:
    assert f.format_percent(Decimal("1.234")) == "+1,23%"
    assert f.format_percent(Decimal("-0.5")) == "-0,50%"
    assert f.format_percent(Decimal("0")) == "0,00%"


def test_integer_and_date() -> None:
    assert f.format_integer(93496300) == "93.496.300"
    assert f.format_date(date(2026, 11, 3)) == "03/11/2026"


@pytest.mark.parametrize(
    ("ms", "expected"), [(1500, "1,5 s"), (125_000, "2 min 05 s"), (3_900_000, "1 h 05 min")]
)
def test_duration(ms: int, expected: str) -> None:
    assert f.format_duration_ms(ms) == expected


def test_elapsed_never_negative() -> None:
    a = datetime(2026, 1, 1, 12, tzinfo=UTC)
    assert f.format_elapsed(a, a.replace(hour=11)) == "0,0 s"
