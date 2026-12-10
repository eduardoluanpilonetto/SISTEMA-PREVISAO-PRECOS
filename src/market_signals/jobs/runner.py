"""Executor de jobs: trava, registro no banco e log estruturado de cada execução (RNF-009).

Ordem no fim de cada execução: primeiro o log `job_finished` (não depende do banco), depois
a gravação em `job_runs`. Se a gravação falhar, registra `job_run_persist_failed` com o
`run_id` e devolve `persisted=False`; a exceção original do job nunca é escondida.
"""

import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

import structlog
from sqlalchemy import Engine

from market_signals.jobs.lock import JobLock, LockHandle
from market_signals.jobs.repository import JobRunRepository
from market_signals.logging_setup import get_logger
from market_signals.redaction import redact, redact_value
from market_signals.timeutils import ensure_utc, to_iso_utc, utc_now

MAX_ERROR_MESSAGE_LENGTH = 2000


class JobStatus(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED_LOCKED = "skipped_locked"


@dataclass(frozen=True)
class JobContext:
    run_id: uuid.UUID
    job_name: str
    logger: structlog.stdlib.BoundLogger
    params: Mapping[str, str] = field(default_factory=dict)
    # Banco da aplicação, para jobs que leem ou gravam dados (None em testes unitários).
    engine: Engine | None = None


PARTIAL_FAILURE = "PartialFailure"


@dataclass(frozen=True)
class JobResult:
    items_processed: int
    # Resumo específico do job gravado em job_runs.details (ex.: candles novos, ativos com
    # falha, hash do universo). Deve ser serializável em JSON e sem segredos.
    details: Mapping[str, Any] = field(default_factory=dict)
    # Falha parcial: o que deu certo fica gravado, mas a execução termina como 'failed' com
    # esta mensagem (redigida) em job_runs.error_message.
    failure_message: str | None = None

    def __post_init__(self) -> None:
        if self.items_processed < 0:
            raise ValueError("items_processed não pode ser negativo.")


Job = Callable[[JobContext], JobResult]


@dataclass(frozen=True)
class JobOutcome:
    job_name: str
    status: JobStatus
    run_id: uuid.UUID | None = None
    items_processed: int | None = None
    duration_ms: int | None = None
    error_type: str | None = None
    # False quando o fim da execução não pôde ser gravado em job_runs (log é a referência).
    persisted: bool = True
    # False quando a trava foi perdida durante a execução (conexão caiu).
    lock_held_until_end: bool = True


@dataclass(frozen=True)
class _Finish:
    status: JobStatus
    finished_at: datetime
    duration_ms: int
    items_processed: int | None
    error_type: str | None = None
    error_message: str | None = None
    details: Mapping[str, Any] | None = None


def _duration_ms(started_at: datetime, finished_at: datetime) -> int:
    return max(0, round((finished_at - started_at).total_seconds() * 1000))


class JobRunner:
    def __init__(
        self,
        lock: JobLock,
        repository: JobRunRepository,
        *,
        clock: Callable[[], datetime] = utc_now,
        runtime: Callable[[], dict[str, Any]] | None = None,
        engine: Engine | None = None,
    ) -> None:
        self._engine = engine
        self._lock = lock
        self._repository = repository
        self._raw_clock = clock
        self._runtime = runtime or _default_runtime
        self._log = get_logger("market_signals.jobs")

    def _clock(self) -> datetime:
        return ensure_utc(self._raw_clock())

    def run(self, job_name: str, job: Job, params: Mapping[str, str] | None = None) -> JobOutcome:
        with self._lock.hold(job_name) as handle:
            if not handle.acquired:
                self._log.warning(
                    "job_skipped_locked",
                    job_name=job_name,
                    status=JobStatus.SKIPPED_LOCKED.value,
                    reason="outra execução do mesmo job está em andamento",
                )
                return JobOutcome(job_name=job_name, status=JobStatus.SKIPPED_LOCKED)
            return self._run_locked(job_name, job, dict(params or {}), handle)

    def _run_locked(
        self, job_name: str, job: Job, params: dict[str, str], handle: LockHandle
    ) -> JobOutcome:
        run_id = uuid.uuid4()
        started_at = self._clock()
        log = self._log.bind(run_id=str(run_id), job_name=job_name)
        # Sem registro de início não há execução: a falha aqui propaga e nada foi processado.
        self._repository.start(run_id, job_name, started_at, self._runtime())
        log.info("job_started", started_at=to_iso_utc(started_at))

        pending: BaseException | None = None
        with structlog.contextvars.bound_contextvars(run_id=str(run_id), job_name=job_name):
            try:
                result = job(
                    JobContext(
                        run_id=run_id,
                        job_name=job_name,
                        logger=log,
                        params=params,
                        engine=self._engine,
                    )
                )
                if not isinstance(result, JobResult):
                    raise TypeError("O job deve retornar JobResult.")
                finish = self._result_finish(started_at, result)
                exc_for_log: BaseException | None = None
            except BaseException as exc:
                finish = self._finish(
                    started_at,
                    JobStatus.FAILED,
                    None,
                    error_type=type(exc).__name__,
                    error_message=redact(str(exc))[:MAX_ERROR_MESSAGE_LENGTH],
                )
                exc_for_log = exc
                if not isinstance(exc, Exception):
                    pending = exc  # KeyboardInterrupt/SystemExit: registra e repropaga

            lock_held = handle.still_held()
            if not lock_held:
                log.warning(
                    "job_lock_lost",
                    reason="conexão da trava caiu durante a execução; outra execução pode "
                    "ter rodado em paralelo (a idempotência das tabelas evita duplicatas)",
                )
            self._log_finish(log, started_at, finish, exc_for_log)
            persisted = self._persist_finish(log, run_id, finish)

        if pending is not None:
            raise pending
        return JobOutcome(
            job_name=job_name,
            status=finish.status,
            run_id=run_id,
            items_processed=finish.items_processed,
            duration_ms=finish.duration_ms,
            error_type=finish.error_type,
            persisted=persisted,
            lock_held_until_end=lock_held,
        )

    def _result_finish(self, started_at: datetime, result: JobResult) -> _Finish:
        if result.failure_message is None:
            return self._finish(
                started_at,
                JobStatus.SUCCEEDED,
                result.items_processed,
                details=result.details,
            )
        return self._finish(
            started_at,
            JobStatus.FAILED,
            result.items_processed,
            error_type=PARTIAL_FAILURE,
            error_message=redact(result.failure_message)[:MAX_ERROR_MESSAGE_LENGTH],
            details=result.details,
        )

    def _finish(
        self,
        started_at: datetime,
        status: JobStatus,
        items_processed: int | None,
        *,
        error_type: str | None = None,
        error_message: str | None = None,
        details: Mapping[str, Any] | None = None,
    ) -> _Finish:
        finished_at = self._clock()
        return _Finish(
            status,
            finished_at,
            _duration_ms(started_at, finished_at),
            items_processed,
            error_type,
            error_message,
            # Achado 11 (M1A): details também passa pelo redator antes de ser gravado e exibido.
            redact_value(dict(details)) if details is not None else None,
        )

    def _log_finish(
        self,
        log: structlog.stdlib.BoundLogger,
        started_at: datetime,
        finish: _Finish,
        exc: BaseException | None,
    ) -> None:
        fields: dict[str, Any] = {
            "status": finish.status.value,
            "started_at": to_iso_utc(started_at),
            "finished_at": to_iso_utc(finish.finished_at),
            "duration_ms": finish.duration_ms,
            "items_processed": finish.items_processed,
        }
        if finish.error_type == PARTIAL_FAILURE:
            log.error(
                "job_finished",
                error_type=finish.error_type,
                error_message=finish.error_message,
                **fields,
            )
        elif exc is None:
            log.info("job_finished", **fields)
        else:
            log.error("job_finished", error_type=finish.error_type, exc_info=exc, **fields)

    def _persist_finish(
        self, log: structlog.stdlib.BoundLogger, run_id: uuid.UUID, finish: _Finish
    ) -> bool:
        try:
            self._repository.finish(
                run_id,
                status=finish.status.value,
                finished_at=finish.finished_at,
                duration_ms=finish.duration_ms,
                items_processed=finish.items_processed,
                error_type=finish.error_type,
                error_message=finish.error_message,
                details=finish.details,
            )
        except Exception as exc:
            log.error(
                "job_run_persist_failed",
                status=finish.status.value,
                error_type=type(exc).__name__,
                reason="fim da execução não gravado em job_runs; o log job_finished vale",
            )
            return False
        return True


def _default_runtime() -> dict[str, Any]:
    from market_signals.runtime import runtime_info

    return runtime_info()
