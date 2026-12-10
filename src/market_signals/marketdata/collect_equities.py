"""Job `marketdata.equities_d1`: coleta sob demanda do OHLCV bruto D1 das ações (US-094).

Uso: `market-signals jobs run marketdata.equities_d1 [--param start=AAAA-MM-DD]
[--param end=AAAA-MM-DD] [--param refresh=true]`. Padrão: do 1º dia do mês, 12 meses atrás,
até hoje (data de Brasília). `refresh=true` ignora o cache e baixa de novo (detecta valores
alterados pela fonte, que viram versões novas).

Grava pela camada ponto no tempo da US-008, com fonte do catálogo (US-005) e `available_at`
pela convenção do ADR-006. Nada é interpolado, preenchido ou ajustado. Falha de um arquivo
não impede gravar os demais; a execução termina 'failed' listando arquivos e ativos com falha.
"""

import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

import structlog
from sqlalchemy import Engine

from market_signals.config import get_settings
from market_signals.jobs.runner import JobContext, JobResult
from market_signals.marketdata import b3_cotahist as b3
from market_signals.marketdata.availability import available_at_for
from market_signals.marketdata.candles import CandleInput, CandleStore, DayBasis
from market_signals.marketdata.http import (
    FetchError,
    HttpFetcher,
    NotPublishedError,
    RawResponse,
    build_client,
)
from market_signals.redaction import redact
from market_signals.timeutils import BRASILIA, utc_now
from market_signals.universe import Asset, Universe, default_universe

JOB_NAME = "marketdata.equities_d1"
DEFAULT_MONTHS = 12


class ParameterError(ValueError):
    """Parâmetro do job inválido."""


@dataclass
class _AssetStats:
    candles_read: int = 0
    written: int = 0
    last_session_date: date | None = None


@dataclass
class _RunState:
    stats: dict[str, _AssetStats]
    files_read: list[str] = field(default_factory=list)
    files_from_cache: list[str] = field(default_factory=list)
    files_not_published: list[str] = field(default_factory=list)
    failed_files: list[dict[str, str]] = field(default_factory=list)
    new_candles: int = 0
    new_versions: int = 0
    unchanged: int = 0


def default_start(today: date, months: int = DEFAULT_MONTHS) -> date:
    year, month = today.year, today.month - months
    while month < 1:
        month += 12
        year -= 1
    return date(year, month, 1)


def parse_period(params: dict[str, str] | Any, today: date) -> tuple[date, date, bool]:
    try:
        start = date.fromisoformat(params["start"]) if "start" in params else default_start(today)
        end = date.fromisoformat(params["end"]) if "end" in params else today
    except ValueError as exc:
        raise ParameterError(f"Data inválida (use AAAA-MM-DD): {exc}") from exc
    refresh_raw = str(params.get("refresh", "false")).lower()
    if refresh_raw not in {"true", "false"}:
        raise ParameterError("refresh deve ser true ou false.")
    if start > end:
        raise ParameterError(f"start ({start}) depois de end ({end}).")
    return start, min(end, today), refresh_raw == "true"


def _to_candle(record: b3.CotahistRecord, asset: Asset, fetched_at: datetime) -> CandleInput:
    available_at, approximate = available_at_for(
        record.session_date, DayBasis.B3_SESSION, fetched_at
    )
    return CandleInput(
        asset_id=asset.id,
        source_id=b3.SOURCE_ID,
        session_date=record.session_date,
        day_basis=DayBasis.B3_SESSION,
        source_symbol=record.symbol,
        quote_currency=asset.quote_currency,
        open=record.open,
        high=record.high,
        low=record.low,
        close=record.close,
        volume=record.quantity,
        quote_volume=record.financial_volume,
        available_at=available_at,
        available_at_approximate=approximate,
        collected_at=fetched_at,
    )


def collect_equities_d1(
    *,
    engine: Engine,
    universe: Universe,
    fetcher: HttpFetcher,
    start: date,
    end: date,
    today: date,
    refresh: bool,
    run_id: Any,
    log: structlog.stdlib.BoundLogger,
) -> JobResult:
    universe.source(b3.SOURCE_ID)  # fonte precisa estar no catálogo (RN-007)
    targets = {a.id: a for a in universe.active_equities(today)}
    for asset in targets.values():
        universe.source(asset.primary_source)

    def wanted(symbol: str, day: date) -> bool:
        asset = universe.asset_for_symbol(symbol, day)
        return asset is not None and asset.id in targets

    state = _RunState(stats={asset_id: _AssetStats() for asset_id in targets})
    store = CandleStore(engine)
    annual_done: set[int] = set()
    for planned in b3.plan_files(start, end, today):
        file = planned
        if file.kind is b3.FileKind.ANNUAL and file.first_day.year in annual_done:
            continue
        raw, not_published = _fetch(fetcher, file, refresh, state, log)
        if not_published and file.kind is b3.FileKind.MONTHLY:
            file = b3.annual_fallback(file)
            if file.first_day.year in annual_done:
                continue
            raw, _ = _fetch(fetcher, file, refresh, state, log)
        if raw is None:
            continue
        if file.kind is b3.FileKind.ANNUAL:
            annual_done.add(file.first_day.year)
        try:
            records = list(
                b3.read_records(
                    raw.content, wanted, max(start, file.first_day), min(end, file.last_day)
                )
            )
        except (ValueError, zipfile.BadZipFile, EOFError, OSError, UnicodeError) as exc:
            # Arquivo ilegível: registra e segue para os demais (nada dele é gravado).
            message = redact(f"Erro ao ler {file.name}: {type(exc).__name__}: {exc}")
            state.failed_files.append({"file": file.name, "error": message})
            log.error("cotahist_file_unreadable", file=file.name, error_message=message)
            continue
        candles = []
        for record in records:
            owner = universe.asset_for_symbol(record.symbol, record.session_date)
            assert owner is not None
            candles.append(_to_candle(record, owner, raw.fetched_at))
            stats = state.stats[owner.id]
            stats.candles_read += 1
            if stats.last_session_date is None or record.session_date > stats.last_session_date:
                stats.last_session_date = record.session_date
        summary = store.write(candles, run_id)
        state.new_candles += summary.new_candles
        state.new_versions += summary.new_versions
        state.unchanged += summary.unchanged
        for asset_id, written in summary.per_asset.items():
            state.stats[asset_id].written += written
        log.info(
            "cotahist_file_processed",
            file=file.name,
            from_cache=raw.from_cache,
            candles=len(candles),
            new_candles=summary.new_candles,
            new_versions=summary.new_versions,
        )
    return _result(universe, state, start, end, sorted(targets))


def _fetch(
    fetcher: HttpFetcher,
    file: b3.CotahistFile,
    refresh: bool,
    state: _RunState,
    log: structlog.stdlib.BoundLogger,
) -> tuple[RawResponse | None, bool]:
    """(bruto, não publicado). Falha de rede/servidor vai para `failed_files`."""
    try:
        raw = fetcher.get(
            file.url,
            cache_key=file.name,
            use_cache=file.is_final and not refresh,
            validate=b3.validate_zip,
        )
    except NotPublishedError:
        state.files_not_published.append(file.name)
        log.info("cotahist_file_not_published", file=file.name)
        return None, True
    except FetchError as exc:
        state.failed_files.append({"file": file.name, "error": str(exc)})
        log.error("cotahist_file_failed", file=file.name, error_message=str(exc))
        return None, False
    state.files_read.append(file.name)
    if raw.from_cache:
        state.files_from_cache.append(file.name)
    return raw, False


def _result(
    universe: Universe, state: _RunState, start: date, end: date, targets: list[str]
) -> JobResult:
    failed_assets = targets if state.failed_files else []
    error = (
        "; ".join(f"{f['file']}: {f['error']}" for f in state.failed_files)
        if state.failed_files
        else None
    )
    assets: dict[str, dict[str, Any]] = {}
    for asset_id in targets:
        stats = state.stats[asset_id]
        assets[asset_id] = {
            "status": "failed" if asset_id in failed_assets else "ok",
            "candles_read": stats.candles_read,
            "written": stats.written,
            "last_session_date": stats.last_session_date.isoformat()
            if stats.last_session_date
            else None,
            "error": error if asset_id in failed_assets else None,
        }
    details = {
        "source_id": b3.SOURCE_ID,
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "universe_version": universe.version,
        "universe_config_sha256": universe.config_sha256,
        "new_candles": state.new_candles,
        "new_versions": state.new_versions,
        "unchanged": state.unchanged,
        "files_read": state.files_read,
        "files_from_cache": state.files_from_cache,
        "files_not_published": state.files_not_published,
        "failed_files": state.failed_files,
        "failed_assets": failed_assets,
        "assets": assets,
    }
    failure = None
    if state.failed_files:
        failure = (
            f"{len(state.failed_files)} arquivo(s) da fonte falharam ({error}). "
            f"Ativos com falha no período: {', '.join(failed_assets)}."
        )
    return JobResult(
        items_processed=state.new_candles + state.new_versions,
        details=details,
        failure_message=failure,
    )


def today_in_brasilia(clock: Callable[[], Any] = utc_now) -> date:
    result: date = clock().astimezone(BRASILIA).date()
    return result


def equities_d1_job(ctx: JobContext) -> JobResult:
    if ctx.engine is None:
        raise RuntimeError("O job precisa do banco (engine) para gravar os candles.")
    today = today_in_brasilia()
    start, end, refresh = parse_period(ctx.params, today)
    settings = get_settings()
    with build_client() as client:
        fetcher = HttpFetcher(client, settings.cache_dir / "raw" / b3.SOURCE_ID)
        return collect_equities_d1(
            engine=ctx.engine,
            universe=default_universe(),
            fetcher=fetcher,
            start=start,
            end=end,
            today=today,
            refresh=refresh,
            run_id=ctx.run_id,
            log=ctx.logger,
        )
