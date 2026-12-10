"""Leitura dos dados exibidos pela interface. A interface só lê valores armazenados (RN-037).

`SqlReader` lê o banco com o papel da aplicação; `NoDataReader` representa um banco vazio
(usado em testes de renderização e quando o banco não está configurado).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from sqlalchemy import Engine, Row, func, select, text

from market_signals.db.schema import job_runs
from market_signals.marketdata.candles import CandleStore, StoredCandle, row_to_candle
from market_signals.timeutils import ensure_utc


@dataclass(frozen=True)
class DataUpdate:
    """Última coleta de dados de mercado gravada (indicador global do RF-035)."""

    collected_at: datetime
    source_names: tuple[str, ...]


@dataclass(frozen=True)
class JobRunView:
    run_id: uuid.UUID
    job_name: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    duration_ms: int | None
    items_processed: int | None
    error_type: str | None
    error_message: str | None
    details: dict[str, Any] | None


@dataclass(frozen=True)
class JobRunPage:
    runs: list[JobRunView]
    total: int
    page: int
    page_size: int

    @property
    def pages(self) -> int:
        return max(1, -(-self.total // self.page_size))


class GlobalStatusReader(Protocol):
    def last_data_update(self) -> DataUpdate | None: ...


class MarketReader(GlobalStatusReader, Protocol):
    def last_candles(self, asset_id: str, source_id: str, n: int) -> list[StoredCandle]: ...

    def all_candles(self, asset_id: str, source_id: str) -> list[StoredCandle]: ...

    def latest_run_per_job(self) -> dict[str, JobRunView]: ...

    def job_names(self) -> list[str]: ...

    def job_runs(
        self, *, job_name: str | None, status: str | None, page: int, page_size: int
    ) -> JobRunPage: ...


class NoDataReader:
    """Banco vazio: nenhuma coleta, nenhum candle, nenhuma execução."""

    def last_data_update(self) -> DataUpdate | None:
        return None

    def last_candles(self, asset_id: str, source_id: str, n: int) -> list[StoredCandle]:
        return []

    def all_candles(self, asset_id: str, source_id: str) -> list[StoredCandle]:
        return []

    def latest_run_per_job(self) -> dict[str, JobRunView]:
        return {}

    def job_names(self) -> list[str]:
        return []

    def job_runs(
        self, *, job_name: str | None, status: str | None, page: int, page_size: int
    ) -> JobRunPage:
        return JobRunPage([], 0, page, page_size)


_LAST_CANDLES_SQL = text(
    """
    WITH current AS (
        SELECT DISTINCT ON (session_date) *
        FROM candle_versions
        WHERE asset_id = :asset_id AND source_id = :source_id
        ORDER BY session_date DESC, version DESC
        LIMIT :n
    )
    SELECT c.*, COALESCE(v.status, 'not_validated') AS validation_status
    FROM current c
    LEFT JOIN LATERAL (
        SELECT status FROM candle_validations
        WHERE candle_version_id = c.id ORDER BY decided_at DESC, id DESC LIMIT 1
    ) v ON true
    ORDER BY c.session_date DESC
    """
)

_JOB_COLUMNS = (
    job_runs.c.run_id,
    job_runs.c.job_name,
    job_runs.c.status,
    job_runs.c.started_at,
    job_runs.c.finished_at,
    job_runs.c.duration_ms,
    job_runs.c.items_processed,
    job_runs.c.error_type,
    job_runs.c.error_message,
    job_runs.c.details,
)


def _job_view(row: Row[Any]) -> JobRunView:
    data = row._asdict()
    data["started_at"] = ensure_utc(data["started_at"])
    if data["finished_at"] is not None:
        data["finished_at"] = ensure_utc(data["finished_at"])
    return JobRunView(**data)


class SqlReader:
    def __init__(self, engine: Engine, source_names: dict[str, str]) -> None:
        self._engine = engine
        self._store = CandleStore(engine)
        self._source_names = source_names

    def last_data_update(self) -> DataUpdate | None:
        sql = text(
            "SELECT source_id, max(collected_at) AS at FROM candle_versions GROUP BY source_id"
        )
        with self._engine.connect() as conn:
            rows = conn.execute(sql).all()
        if not rows:
            return None
        latest = max(ensure_utc(r.at) for r in rows)
        names = tuple(
            self._source_names.get(r.source_id, r.source_id)
            for r in sorted(rows, key=lambda r: r.at, reverse=True)
        )
        return DataUpdate(latest, names)

    def last_candles(self, asset_id: str, source_id: str, n: int) -> list[StoredCandle]:
        """Os `n` dias mais recentes (versão vigente de cada dia), do mais novo ao mais antigo."""
        params = {"asset_id": asset_id, "source_id": source_id, "n": n}
        with self._engine.connect() as conn:
            # DISTINCT ON exige ORDER BY começando pela mesma chave: session_date DESC.
            return [row_to_candle(row) for row in conn.execute(_LAST_CANDLES_SQL, params)]

    def all_candles(self, asset_id: str, source_id: str) -> list[StoredCandle]:
        return self._store.latest(asset_id, source_id)

    def latest_run_per_job(self) -> dict[str, JobRunView]:
        query = (
            select(*_JOB_COLUMNS)
            .distinct(job_runs.c.job_name)
            .order_by(job_runs.c.job_name, job_runs.c.started_at.desc())
        )
        with self._engine.connect() as conn:
            return {row.job_name: _job_view(row) for row in conn.execute(query)}

    def job_names(self) -> list[str]:
        query = select(job_runs.c.job_name).distinct().order_by(job_runs.c.job_name)
        with self._engine.connect() as conn:
            return [r[0] for r in conn.execute(query)]

    def job_runs(
        self, *, job_name: str | None, status: str | None, page: int, page_size: int
    ) -> JobRunPage:
        conditions = []
        if job_name is not None:
            conditions.append(job_runs.c.job_name == job_name)
        if status is not None:
            conditions.append(job_runs.c.status == status)
        count = select(func.count()).select_from(job_runs).where(*conditions)
        query = (
            select(*_JOB_COLUMNS)
            .where(*conditions)
            .order_by(job_runs.c.started_at.desc(), job_runs.c.run_id)
            .limit(page_size)
            .offset((page - 1) * page_size)
        )
        with self._engine.connect() as conn:
            total = conn.execute(count).scalar_one()
            runs = [_job_view(row) for row in conn.execute(query)]
        return JobRunPage(runs, int(total), page, page_size)
