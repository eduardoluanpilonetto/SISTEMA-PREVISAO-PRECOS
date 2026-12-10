"""Klines sintéticas no formato da API da Binance (valores calculados à mão)."""

import json
from datetime import UTC, date, datetime, timedelta

DAY_MS = 86_400_000


def kline(day: date, close: str, *, open_: str = "100.00000000") -> list[object]:
    start = int(datetime.combine(day, datetime.min.time(), tzinfo=UTC).timestamp() * 1000)
    return [
        start, open_, "110.00000000", "90.00000000", close, "12.34560000",
        start + DAY_MS - 1, "1234.56000000", 42, "6.0", "600.0", "0",
    ]  # fmt: skip


def payload(days: list[date], closes: list[str]) -> bytes:
    return json.dumps([kline(d, c) for d, c in zip(days, closes, strict=True)]).encode()


def days_from(start: date, n: int) -> list[date]:
    return [start + timedelta(days=i) for i in range(n)]
