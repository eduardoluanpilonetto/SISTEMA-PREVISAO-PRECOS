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


JOBS: dict[str, Job] = {
    "example.heartbeat": example_heartbeat,
}


def get_job(name: str) -> Job:
    try:
        return JOBS[name]
    except KeyError:
        raise UnknownJobError(f"Job desconhecido: {name}. Disponíveis: {sorted(JOBS)}") from None
