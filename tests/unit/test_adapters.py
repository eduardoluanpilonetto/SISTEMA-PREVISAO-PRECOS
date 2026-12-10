from datetime import UTC, datetime

import pytest
from psycopg.adapt import PyFormat

from market_signals.db.adapters import StrictDatetimeBinaryDumper, StrictDatetimeDumper
from market_signals.timeutils import NaiveDatetimeError


@pytest.mark.parametrize("dumper_cls", [StrictDatetimeDumper, StrictDatetimeBinaryDumper])
def test_strict_dumpers_reject_naive_and_accept_aware(dumper_cls: type) -> None:
    dumper = dumper_cls(datetime)
    with pytest.raises(NaiveDatetimeError):
        dumper.upgrade(datetime(2026, 12, 10, 18, 30), PyFormat.AUTO)  # noqa: DTZ001
    assert dumper.upgrade(datetime(2026, 12, 10, 18, 30, tzinfo=UTC), PyFormat.AUTO) is dumper
