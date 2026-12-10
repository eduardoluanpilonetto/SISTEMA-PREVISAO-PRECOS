"""Registro das execuções de jobs no banco (tabela `job_runs`)."""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

from sqlalchemy import Engine, insert, select, update

from market_signals.db.schema import job_runs
from market_signals.timeutils import ensure_utc


@dataclass(frozen=True)
class JobRunRecord:
    run_id: uuid.UUID
    job_name: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    duration_ms: int | None
    items_processed: int | None
    error_type: str | None
    error_message: str | None
    runtime: dict[str, Any] = field(default_factory=dict)
    details: dict[str, Any] | None = None


class JobRunRepository(Protocol):
    def start(
        self, run_id: uuid.UUID, job_name: str, started_at: datetime, runtime: dict[str, Any]
    ) -> None: ...

    def finish(
        self,
        run_id: uuid.UUID,
        *,
        status: str,
        finished_at: datetime,
        duration_ms: int,
        items_processed: int | None,
        error_type: str | None = None,
        error_message: str | None = None,
        details: Mapping[str, Any] | None = None,
    ) -> None: ...

    def get(self, run_id: uuid.UUID) -> JobRunRecord | None: ...


class SqlJobRunRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def start(
        self, run_id: uuid.UUID, job_name: str, started_at: datetime, runtime: dict[str, Any]
    ) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                insert(job_runs).values(
                    run_id=run_id,
                    job_name=job_name,
                    status="running",
                    started_at=started_at,
                    runtime=runtime,
                )
            )

    def finish(
        self,
        run_id: uuid.UUID,
        *,
        status: str,
        finished_at: datetime,
        duration_ms: int,
        items_processed: int | None,
        error_type: str | None = None,
        error_message: str | None = None,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        with self._engine.begin() as conn:
            result = conn.execute(
                update(job_runs)
                .where(job_runs.c.run_id == run_id, job_runs.c.status == "running")
                .values(
                    status=status,
                    finished_at=finished_at,
                    duration_ms=duration_ms,
                    items_processed=items_processed,
                    error_type=error_type,
                    error_message=error_message,
                    details=dict(details) if details is not None else None,
                )
            )
            if result.rowcount != 1:
                raise RuntimeError(f"Execução {run_id} não encontrada ou já finalizada.")

    def get(self, run_id: uuid.UUID) -> JobRunRecord | None:
        with self._engine.connect() as conn:
            row = conn.execute(select(job_runs).where(job_runs.c.run_id == run_id)).one_or_none()
        return None if row is None else JobRunRecord(**row._asdict())


class InMemoryJobRunRepository:
    """Implementação em memória para testes unitários do executor."""

    def __init__(self) -> None:
        self.records: dict[uuid.UUID, JobRunRecord] = {}

    def start(
        self, run_id: uuid.UUID, job_name: str, started_at: datetime, runtime: dict[str, Any]
    ) -> None:
        if run_id in self.records:
            raise RuntimeError(f"Execução {run_id} duplicada.")
        self.records[run_id] = JobRunRecord(
            run_id,
            job_name,
            "running",
            ensure_utc(started_at),
            None,
            None,
            None,
            None,
            None,
            dict(runtime),
        )

    def finish(
        self,
        run_id: uuid.UUID,
        *,
        status: str,
        finished_at: datetime,
        duration_ms: int,
        items_processed: int | None,
        error_type: str | None = None,
        error_message: str | None = None,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        current = self.records.get(run_id)
        if current is None or current.status != "running":
            raise RuntimeError(f"Execução {run_id} não encontrada ou já finalizada.")
        self.records[run_id] = JobRunRecord(
            run_id,
            current.job_name,
            status,
            current.started_at,
            ensure_utc(finished_at),
            duration_ms,
            items_processed,
            error_type,
            error_message,
            current.runtime,
            dict(details) if details is not None else None,
        )

    def get(self, run_id: uuid.UUID) -> JobRunRecord | None:
        return self.records.get(run_id)
