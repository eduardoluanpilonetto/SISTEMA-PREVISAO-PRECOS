"""Tela Saúde dos dados e execuções de jobs (US-098, versão inicial).

Por ativo: última data com candle, último horário de coleta, fonte e status da **última
tentativa** — lido de `job_runs.details.assets` da execução mais recente do job que coleta a
fonte do ativo. Não existe o status "atrasado" nesta versão (depende do calendário B3 e da regra
das 20:00 da US-009); uma execução `running` mostra há quanto tempo está em andamento, sem ser
classificada como abandonada (RF-059).
"""

from dataclasses import dataclass
from datetime import datetime

from market_signals.marketdata.candles import StoredCandle
from market_signals.timeutils import BRASILIA, ensure_utc
from market_signals.universe import Asset, Source, Universe
from market_signals.web.read_model import JobRunView, MarketReader

# Job que coleta cada fonte (US-094, US-095).
JOB_FOR_SOURCE = {
    "b3_cotahist": "marketdata.equities_d1",
    "binance_spot_public": "marketdata.crypto_d1_provisional",
}

STATUS_LABELS = {
    "succeeded": "sucesso",
    "failed": "falha",
    "running": "em andamento",
    "skipped_locked": "pulada (outra execução em andamento)",
}

# Blocos da US-053 ainda sem dados, com as histórias que os entregam.
PENDING_BLOCKS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (
        "Lacunas de pregões",
        "Pregões esperados sem candle, pelo calendário B3.",
        ("US-007", "US-009", "US-053"),
    ),
    (
        "Quarentena",
        "Candles reprovados pela validação e as decisões tomadas.",
        ("US-010", "US-011"),
    ),
    ("Divergências entre fontes", "Diferenças contra a fonte secundária.", ("US-012",)),
    ("Eventos corporativos", "Proventos e desdobramentos carregados ponto no tempo.", ("US-014",)),
    ("Cobertura do histórico", "Anos e ativos cobertos pela carga histórica.", ("US-013",)),
    (
        "Tarefas agendadas e pontualidade",
        "Execuções esperadas, perdidas e atrasadas.",
        ("US-004", "US-039", "US-053"),
    ),
    ("Backup", "Último backup externo e restauração verificada.", ("US-044",)),
    (
        "Âncora externa e relógio",
        "Verificação do relógio e âncora da cadeia de hashes.",
        ("US-038",),
    ),
    ("Disco e consumo de API", "Espaço em disco e uso dos limites das fontes.", ("US-053",)),
)


@dataclass(frozen=True)
class AttemptView:
    status: str  # ok | failed | running | none
    run: JobRunView | None
    error: str | None
    failed_today: bool


@dataclass(frozen=True)
class AssetHealth:
    asset: Asset
    source: Source
    last: StoredCandle | None
    attempt: AttemptView


def _attempt(asset: Asset, run: JobRunView | None, today: datetime) -> AttemptView:
    if run is None:
        return AttemptView("none", None, None, False)
    if run.status == "running":
        return AttemptView("running", run, None, False)
    assets = (run.details or {}).get("assets", {})
    entry = assets.get(asset.id) if isinstance(assets, dict) else None
    if isinstance(entry, dict) and entry.get("status") == "ok":
        return AttemptView("ok", run, None, False)
    if entry is None and run.status == "succeeded":
        return AttemptView("ok", run, None, False)
    error = (entry or {}).get("error") if isinstance(entry, dict) else None
    error = error or run.error_message or "falha sem mensagem registrada"
    finished = run.finished_at or run.started_at
    same_day = ensure_utc(finished).astimezone(BRASILIA).date() == today.astimezone(BRASILIA).date()
    return AttemptView("failed", run, str(error), same_day)


def build_asset_health(
    universe: Universe, reader: MarketReader, now: datetime
) -> list[AssetHealth]:
    latest = reader.latest_run_per_job()
    rows = []
    for asset in universe.displayable_assets():
        source = universe.source(asset.primary_source)
        candles = reader.last_candles(asset.id, source.id, 1)
        run = latest.get(JOB_FOR_SOURCE.get(source.id, ""))
        rows.append(
            AssetHealth(asset, source, candles[0] if candles else None, _attempt(asset, run, now))
        )
    return rows
