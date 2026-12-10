"""Leitor em memória com candles de fixture (só testes; nada disso vai para o banco oficial)."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from market_signals.marketdata.candles import DayBasis, StoredCandle, ValidationStatus
from market_signals.web.read_model import DataUpdate, JobRunPage, JobRunView, NoDataReader


def stored(
    asset_id: str,
    day: date,
    close: str,
    *,
    source_id: str = "b3_cotahist",
    collected: datetime = datetime(2026, 12, 10, 19, 0, tzinfo=UTC),
    day_basis: DayBasis = DayBasis.B3_SESSION,
    approximate: bool = True,
    version: int = 1,
    status: ValidationStatus = ValidationStatus.NOT_VALIDATED,
) -> StoredCandle:
    value = Decimal(close)
    return StoredCandle(
        id=abs(hash((asset_id, day, version))) % 10**9,
        asset_id=asset_id,
        source_id=source_id,
        session_date=day,
        day_basis=day_basis,
        version=version,
        source_symbol="X",
        quote_currency="BRL",
        open=value - Decimal("0.10"),
        high=value + Decimal("0.20"),
        low=value - Decimal("0.30"),
        close=value,
        volume=Decimal(1000),
        quote_volume=None,
        available_at=collected if not approximate else datetime(2026, 12, 10, 3, 0, tzinfo=UTC),
        available_at_approximate=approximate,
        collected_at=collected,
        run_id=None,
        validation_status=status,
    )


class FixtureReader(NoDataReader):
    def __init__(
        self,
        candles: dict[str, list[StoredCandle]] | None = None,
        runs: list[JobRunView] | None = None,
    ) -> None:
        self.candles = candles or {}
        self.runs = runs or []
        self.source_names: tuple[str, ...] = ("Fonte de teste",)

    def last_data_update(self) -> DataUpdate | None:
        all_ = [c for cs in self.candles.values() for c in cs]
        if not all_:
            return None
        return DataUpdate(max(c.collected_at for c in all_), self.source_names)

    def last_candles(self, asset_id: str, source_id: str, n: int) -> list[StoredCandle]:
        found = [c for c in self.candles.get(asset_id, []) if c.source_id == source_id]
        return sorted(found, key=lambda c: c.session_date, reverse=True)[:n]

    def all_candles(self, asset_id: str, source_id: str) -> list[StoredCandle]:
        found = [c for c in self.candles.get(asset_id, []) if c.source_id == source_id]
        return sorted(found, key=lambda c: c.session_date)

    def latest_run_per_job(self) -> dict[str, JobRunView]:
        latest: dict[str, JobRunView] = {}
        for run in sorted(self.runs, key=lambda r: r.started_at):
            latest[run.job_name] = run
        return latest

    def job_names(self) -> list[str]:
        return sorted({r.job_name for r in self.runs})

    def job_runs(
        self, *, job_name: str | None, status: str | None, page: int, page_size: int
    ) -> JobRunPage:
        runs = [
            r
            for r in sorted(self.runs, key=lambda r: r.started_at, reverse=True)
            if (job_name is None or r.job_name == job_name)
            and (status is None or r.status == status)
        ]
        start = (page - 1) * page_size
        return JobRunPage(runs[start : start + page_size], len(runs), page, page_size)


def run_view(
    job_name: str,
    status: str,
    started: datetime,
    *,
    finished: datetime | None = None,
    details: dict[str, object] | None = None,
    error: str | None = None,
    items: int | None = None,
) -> JobRunView:
    return JobRunView(
        run_id=uuid.uuid4(),
        job_name=job_name,
        status=status,
        started_at=started,
        finished_at=finished,
        duration_ms=None if finished is None else int((finished - started).total_seconds() * 1000),
        items_processed=items,
        error_type="PartialFailure" if error else None,
        error_message=error,
        details=details,
    )
