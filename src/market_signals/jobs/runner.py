"""Executor de jobs: trava, registro no banco e log estruturado de cada execução (RNF-009)."""

import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any

import structlog

from market_signals.jobs.lock import JobLock
from market_signals.jobs.repository import JobRunRepository
from market_signals.logging_setup import get_logger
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


@dataclass(frozen=True)
class JobResult:
    items_processed: int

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
    ) -> None:
        self._lock = lock
        self._repository = repository
        self._raw_clock = clock
        self._runtime = runtime or _default_runtime
        self._log = get_logger("market_signals.jobs")

    def _clock(self) -> datetime:
        return ensure_utc(self._raw_clock())

    def run(self, job_name: str, job: Job, params: Mapping[str, str] | None = None) -> JobOutcome:
        with self._lock.hold(job_name) as acquired:
            if not acquired:
                self._log.warning(
                    "job_skipped_locked",
                    job_name=job_name,
                    status=JobStatus.SKIPPED_LOCKED.value,
                    reason="outra execução do mesmo job está em andamento",
                )
                return JobOutcome(job_name=job_name, status=JobStatus.SKIPPED_LOCKED)
            return self._run_locked(job_name, job, dict(params or {}))

    def _run_locked(self, job_name: str, job: Job, params: dict[str, str]) -> JobOutcome:
        run_id = uuid.uuid4()
        started_at = self._clock()
        log = self._log.bind(run_id=str(run_id), job_name=job_name)
        self._repository.start(run_id, job_name, started_at, self._runtime())
        log.info("job_started", started_at=to_iso_utc(started_at))

        with structlog.contextvars.bound_contextvars(run_id=str(run_id), job_name=job_name):
            try:
                result = job(
                    JobContext(run_id=run_id, job_name=job_name, logger=log, params=params)
                )
                if not isinstance(result, JobResult):
                    raise TypeError("O job deve retornar JobResult.")
            except BaseException as exc:
                outcome = self._finish_failed(log, run_id, job_name, started_at, exc)
                if not isinstance(exc, Exception):
                    raise
                return outcome

        finished_at = self._clock()
        duration_ms = _duration_ms(started_at, finished_at)
        self._repository.finish(
            run_id,
            status=JobStatus.SUCCEEDED.value,
            finished_at=finished_at,
            duration_ms=duration_ms,
            items_processed=result.items_processed,
        )
        log.info(
            "job_finished",
            status=JobStatus.SUCCEEDED.value,
            started_at=to_iso_utc(started_at),
            finished_at=to_iso_utc(finished_at),
            duration_ms=duration_ms,
            items_processed=result.items_processed,
        )
        return JobOutcome(
            job_name=job_name,
            status=JobStatus.SUCCEEDED,
            run_id=run_id,
            items_processed=result.items_processed,
            duration_ms=duration_ms,
        )

    def _finish_failed(
        self,
        log: structlog.stdlib.BoundLogger,
        run_id: uuid.UUID,
        job_name: str,
        started_at: datetime,
        exc: BaseException,
    ) -> JobOutcome:
        finished_at = self._clock()
        duration_ms = _duration_ms(started_at, finished_at)
        error_type = type(exc).__name__
        self._repository.finish(
            run_id,
            status=JobStatus.FAILED.value,
            finished_at=finished_at,
            duration_ms=duration_ms,
            items_processed=None,
            error_type=error_type,
            error_message=str(exc)[:MAX_ERROR_MESSAGE_LENGTH],
        )
        log.error(
            "job_finished",
            status=JobStatus.FAILED.value,
            started_at=to_iso_utc(started_at),
            finished_at=to_iso_utc(finished_at),
            duration_ms=duration_ms,
            items_processed=None,
            error_type=error_type,
            exc_info=exc,
        )
        return JobOutcome(
            job_name=job_name,
            status=JobStatus.FAILED,
            run_id=run_id,
            duration_ms=duration_ms,
            error_type=error_type,
        )


def _default_runtime() -> dict[str, Any]:
    from market_signals.runtime import runtime_info

    return runtime_info()
