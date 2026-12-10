from datetime import UTC, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy.dialects import postgresql

from market_signals.db.types import UTCDateTime
from market_signals.timeutils import NaiveDatetimeError, ensure_utc, to_iso_utc, utc_now

BRT = ZoneInfo("America/Sao_Paulo")


def test_utc_now_is_aware_utc() -> None:
    now = utc_now()
    assert now.tzinfo is not None
    assert now.utcoffset() == timedelta(0)


def test_ensure_utc_rejects_naive_datetime() -> None:
    with pytest.raises(NaiveDatetimeError):
        ensure_utc(datetime(2026, 12, 10, 21, 5))  # noqa: DTZ001 - caso de teste intencional


def test_ensure_utc_converts_brt_to_utc() -> None:
    # RNF-006: 21:40 BRT do dia 9 = 00:40 UTC do dia 10.
    brt = datetime(2026, 12, 9, 21, 40, tzinfo=BRT)
    assert ensure_utc(brt) == datetime(2026, 12, 10, 0, 40, tzinfo=UTC)
    assert ensure_utc(brt).tzinfo is UTC


def test_ensure_utc_keeps_instant_for_arbitrary_offset() -> None:
    value = datetime(2026, 1, 1, 12, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    assert ensure_utc(value) == value
    assert ensure_utc(value).hour == 6


def test_to_iso_utc_has_explicit_offset() -> None:
    assert to_iso_utc(datetime(2026, 12, 10, 3, 0, tzinfo=UTC)) == "2026-12-10T03:00:00+00:00"


def test_utc_column_type_rejects_naive_on_write() -> None:
    column_type = UTCDateTime()
    with pytest.raises(NaiveDatetimeError):
        column_type.process_bind_param(
            datetime(2026, 12, 10),  # noqa: DTZ001
            postgresql.dialect(),
        )


def test_utc_column_type_normalizes_to_utc_on_read() -> None:
    column_type = UTCDateTime()
    read = column_type.process_result_value(
        datetime(2026, 12, 9, 22, 0, tzinfo=BRT), postgresql.dialect()
    )
    assert read == datetime(2026, 12, 10, 1, 0, tzinfo=UTC)
    assert read is not None and read.tzinfo is UTC
    assert column_type.process_bind_param(None, postgresql.dialect()) is None
    assert column_type.process_result_value(None, postgresql.dialect()) is None
