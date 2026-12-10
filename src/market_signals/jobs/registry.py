"""Catálogo dos jobs disponíveis para o executor e para o agendador."""

import time

from market_signals.jobs.runner import Job, JobContext, JobResult


class UnknownJobError(KeyError):
    """Job não cadastrado."""


def example_heartbeat(ctx: JobContext) -> JobResult:
    """Job de exemplo: processa N itens fictícios (parâmetro `items`, padrão 3).

    O parâmetro opcional `sleep_seconds` segura a execução, para demonstrar a trava
    disparando o mesmo job em dois terminais.
    """
    items = int(ctx.params.get("items", "3"))
    if items < 0:
        raise ValueError("O parâmetro items deve ser >= 0.")
    sleep_seconds = float(ctx.params.get("sleep_seconds", "0"))
    for index in range(items):
        ctx.logger.debug("example_item_processed", item_index=index)
    if sleep_seconds > 0:
        time.sleep(sleep_seconds)
    return JobResult(items_processed=items)


def _equities_d1(ctx: JobContext) -> JobResult:
    from market_signals.marketdata.collect_equities import equities_d1_job

    return equities_d1_job(ctx)


def _crypto_d1_provisional(ctx: JobContext) -> JobResult:
    from market_signals.marketdata.collect_crypto_provisional import crypto_d1_provisional_job

    return crypto_d1_provisional_job(ctx)


JOBS: dict[str, Job] = {
    "example.heartbeat": example_heartbeat,
    # US-094: OHLCV bruto D1 das ações do universo (B3 COTAHIST, ADR-006).
    "marketdata.equities_d1": _equities_d1,
    # US-095: BTC/USDT e ETH/USDT D1, fonte provisória, só visualização (ADR-006, D-10).
    "marketdata.crypto_d1_provisional": _crypto_d1_provisional,
}


def get_job(name: str) -> Job:
    try:
        return JOBS[name]
    except KeyError:
        raise UnknownJobError(f"Job desconhecido: {name}. Disponíveis: {sorted(JOBS)}") from None
