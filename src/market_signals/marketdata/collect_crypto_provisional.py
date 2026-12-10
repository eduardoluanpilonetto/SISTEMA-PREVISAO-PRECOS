"""Job `marketdata.crypto_d1_provisional`: BTC/USDT e ETH/USDT D1 de fonte provisória (US-095).

Só **visualização** (D-10): os ativos têm papel `visualization`, ficam fora do universo de
ações e do universo cripto top 100, nunca são usados por modelo e a fonte é rotulada
"fonte provisória — exchange de referência ainda não definida (Q-17)". A futura exchange de
referência (US-003) entra como **outra fonte** do catálogo: esta série não é misturada nem
renomeada (RN-008).

- Candle D1 = dia UTC (RN-002); só candles **fechados** são gravados (nunca o em formação).
- Limites: peso de requisição por minuto com margem de 20% abaixo do publicado (6.000/min no
  `exchangeInfo` em 2026-12-10) e recuo exponencial em 429/418/5xx (via `HttpFetcher`).
- Reexecução não duplica (camada ponto no tempo da US-008).

Uso: `market-signals jobs run marketdata.crypto_d1_provisional [--param start=AAAA-MM-DD]
[--param end=AAAA-MM-DD]`. Padrão: 1º dia do mês, 12 meses atrás, até ontem (UTC).
"""

import json
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any

import structlog
from sqlalchemy import Engine

from market_signals.config import get_settings
from market_signals.jobs.runner import JobContext, JobResult
from market_signals.marketdata.availability import available_at_for
from market_signals.marketdata.candles import CandleInput, CandleStore, DayBasis
from market_signals.marketdata.collect_equities import ParameterError, default_start
from market_signals.marketdata.http import FetchError, HttpFetcher, build_client
from market_signals.timeutils import ensure_utc, utc_now
from market_signals.universe import Asset, Universe, default_universe

JOB_NAME = "marketdata.crypto_d1_provisional"
SOURCE_ID = "binance_spot_public"
KLINES_URL = "https://data-api.binance.vision/api/v3/klines"
PUBLISHED_WEIGHT_PER_MINUTE = 6000
SAFETY_MARGIN = Decimal("0.20")
KLINES_WEIGHT = 2
MAX_KLINES_PER_REQUEST = 1000
DAY_MS = 86_400_000


class WeightBudget:
    """Janela deslizante de 60 s: nunca passa de 80% do peso publicado por minuto."""

    def __init__(
        self,
        limit_per_minute: int = PUBLISHED_WEIGHT_PER_MINUTE,
        margin: Decimal = SAFETY_MARGIN,
        *,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.allowed = int(Decimal(limit_per_minute) * (1 - margin))
        self._events: deque[tuple[float, int]] = deque()
        self._monotonic = monotonic
        self._sleep = sleep

    def acquire(self, weight: int) -> None:
        if weight > self.allowed:
            raise ValueError("Peso da requisição acima do orçamento por minuto.")
        while True:
            now = self._monotonic()
            while self._events and now - self._events[0][0] >= 60:
                self._events.popleft()
            used = sum(w for _, w in self._events)
            if used + weight <= self.allowed:
                self._events.append((now, weight))
                return
            self._sleep(60 - (now - self._events[0][0]))


@dataclass(frozen=True)
class Kline:
    open_time: datetime
    close_time: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    quote_volume: Decimal


def parse_klines(payload: bytes) -> list[Kline]:
    rows = json.loads(payload)
    if not isinstance(rows, list):
        raise ValueError(f"Resposta inesperada da fonte: {str(rows)[:200]}")
    klines = []
    for row in rows:
        open_time = datetime.fromtimestamp(int(row[0]) / 1000, UTC)
        if open_time.time() != datetime.min.time():
            raise ValueError(f"Candle D1 não começa às 00:00 UTC: {open_time.isoformat()}")
        klines.append(
            Kline(
                open_time=open_time,
                close_time=datetime.fromtimestamp(int(row[6]) / 1000, UTC),
                open=Decimal(row[1]),
                high=Decimal(row[2]),
                low=Decimal(row[3]),
                close=Decimal(row[4]),
                volume=Decimal(row[5]),
                quote_volume=Decimal(row[7]),
            )
        )
    return klines


def _ms(day: date) -> int:
    return int(datetime.combine(day, datetime.min.time(), tzinfo=UTC).timestamp() * 1000)


def parse_period(params: Any, now: datetime) -> tuple[date, date]:
    yesterday = ensure_utc(now).date() - timedelta(days=1)
    try:
        start = (
            date.fromisoformat(params["start"]) if "start" in params else default_start(yesterday)
        )
        end = date.fromisoformat(params["end"]) if "end" in params else yesterday
    except ValueError as exc:
        raise ParameterError(f"Data inválida (use AAAA-MM-DD): {exc}") from exc
    if start > end:
        raise ParameterError(f"start ({start}) depois de end ({end}).")
    return start, min(end, yesterday)


def _fetch_symbol(
    fetcher: HttpFetcher,
    budget: WeightBudget,
    symbol: str,
    start: date,
    end: date,
    clock: Callable[[], datetime],
) -> list[tuple[Kline, datetime]]:
    """Klines do período, em páginas de até 1000, com o instante de coleta de cada página."""
    collected: list[tuple[Kline, datetime]] = []
    cursor = start
    while cursor <= end:
        budget.acquire(KLINES_WEIGHT)
        page_end = min(end, cursor + timedelta(days=MAX_KLINES_PER_REQUEST - 1))
        stamp = ensure_utc(clock())
        raw = fetcher.get(
            KLINES_URL,
            params={
                "symbol": symbol,
                "interval": "1d",
                "startTime": _ms(cursor),
                "endTime": _ms(page_end) + DAY_MS - 1,
                "limit": MAX_KLINES_PER_REQUEST,
            },
            cache_key=f"{symbol}/{cursor:%Y%m%d}-{page_end:%Y%m%d}_{stamp:%Y%m%dT%H%M%S%fZ}.json",
            use_cache=False,
        )
        collected += [(k, raw.fetched_at) for k in parse_klines(raw.content)]
        cursor = page_end + timedelta(days=1)
    return collected


def _to_candle(asset: Asset, symbol: str, kline: Kline, fetched_at: datetime) -> CandleInput:
    day = kline.open_time.date()
    available_at, approximate = available_at_for(day, DayBasis.UTC_DAY, fetched_at)
    return CandleInput(
        asset_id=asset.id,
        source_id=SOURCE_ID,
        session_date=day,
        day_basis=DayBasis.UTC_DAY,
        source_symbol=symbol,
        quote_currency=asset.quote_currency,
        open=kline.open,
        high=kline.high,
        low=kline.low,
        close=kline.close,
        volume=kline.volume,
        quote_volume=kline.quote_volume,
        available_at=available_at,
        available_at_approximate=approximate,
        collected_at=fetched_at,
    )


def collect_crypto_provisional(
    *,
    engine: Engine,
    universe: Universe,
    fetcher: HttpFetcher,
    budget: WeightBudget,
    start: date,
    end: date,
    run_id: Any,
    log: structlog.stdlib.BoundLogger,
    clock: Callable[[], datetime] = utc_now,
) -> JobResult:
    universe.source(SOURCE_ID)
    store = CandleStore(engine)
    assets_out: dict[str, dict[str, Any]] = {}
    totals = {"new_candles": 0, "new_versions": 0, "unchanged": 0, "skipped_open": 0}
    failures: list[str] = []
    for asset in universe.visualization_assets():
        if asset.primary_source != SOURCE_ID:
            continue
        ticker = asset.current_ticker
        symbol = ticker.source_symbol or ticker.symbol.replace("/", "")
        try:
            rows = _fetch_symbol(fetcher, budget, symbol, start, end, clock)
        except (FetchError, ValueError) as exc:
            failures.append(f"{asset.id}: {exc}")
            assets_out[asset.id] = {"status": "failed", "error": str(exc), "written": 0}
            log.error("crypto_symbol_failed", asset_id=asset.id, error_message=str(exc))
            continue
        # Só candles fechados: o fim do dia UTC precisa estar antes do momento da coleta.
        closed = [(k, at) for k, at in rows if k.close_time < at]
        totals["skipped_open"] += len(rows) - len(closed)
        summary = store.write([_to_candle(asset, symbol, k, at) for k, at in closed], run_id)
        totals["new_candles"] += summary.new_candles
        totals["new_versions"] += summary.new_versions
        totals["unchanged"] += summary.unchanged
        last = max((k.open_time.date() for k, _ in closed), default=None)
        assets_out[asset.id] = {
            "status": "ok",
            "candles_read": len(closed),
            "written": summary.written,
            "last_session_date": last.isoformat() if last else None,
            "error": None,
        }
    details = {
        "source_id": SOURCE_ID,
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "universe_version": universe.version,
        "universe_config_sha256": universe.config_sha256,
        **totals,
        "requests": fetcher.requests_made,
        "weight_budget_per_minute": budget.allowed,
        "failed_assets": [a for a, v in assets_out.items() if v["status"] == "failed"],
        "assets": assets_out,
    }
    return JobResult(
        items_processed=totals["new_candles"] + totals["new_versions"],
        details=details,
        failure_message="; ".join(failures) if failures else None,
    )


def crypto_d1_provisional_job(ctx: JobContext) -> JobResult:
    if ctx.engine is None:
        raise RuntimeError("O job precisa do banco (engine) para gravar os candles.")
    start, end = parse_period(ctx.params, utc_now())
    settings = get_settings()
    with build_client(timeout_seconds=30.0) as client:
        fetcher = HttpFetcher(
            client, settings.cache_dir / "raw" / SOURCE_ID, min_interval_seconds=0.5
        )
        return collect_crypto_provisional(
            engine=ctx.engine,
            universe=default_universe(),
            fetcher=fetcher,
            budget=WeightBudget(),
            start=start,
            end=end,
            run_id=ctx.run_id,
            log=ctx.logger,
        )
