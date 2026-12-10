import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from market_signals.jobs.lock import InMemoryLock, InMemoryLockHandle
from market_signals.jobs.registry import UnknownJobError, example_heartbeat, get_job
from market_signals.jobs.repository import InMemoryJobRunRepository
from market_signals.jobs.runner import JobContext, JobResult, JobRunner, JobStatus
from market_signals.logging_setup import configure_logging
from market_signals.timeutils import NaiveDatetimeError
from tests.conftest import read_log_records

T0 = datetime(2026, 12, 10, 21, 30, 0, tzinfo=UTC)


class FakeClock:
    """Relógio determinístico: cada chamada avança `step`."""

    def __init__(self, start: datetime, step: timedelta) -> None:
        self._next = start
        self._step = step

    def __call__(self) -> datetime:
        current = self._next
        self._next += self._step
        return current


def make_runner(
    repo: InMemoryJobRunRepository, lock: InMemoryLock | None = None, step_ms: int = 1500
) -> JobRunner:
    return JobRunner(
        lock or InMemoryLock(),
        repo,
        clock=FakeClock(T0, timedelta(milliseconds=step_ms)),
        runtime=lambda: {"python_version": "3.12.x"},
    )


def test_successful_run_is_recorded_and_logged(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    repo = InMemoryJobRunRepository()

    outcome = make_runner(repo).run("example.heartbeat", example_heartbeat, {"items": "4"})

    assert outcome.status is JobStatus.SUCCEEDED
    assert outcome.items_processed == 4
    assert outcome.duration_ms == 1500
    assert outcome.run_id is not None
    record = repo.get(outcome.run_id)
    assert record is not None
    assert record.status == "succeeded"
    assert record.started_at == T0
    assert record.finished_at == T0 + timedelta(milliseconds=1500)
    assert record.duration_ms == 1500
    assert record.items_processed == 4
    assert record.runtime == {"python_version": "3.12.x"}

    finished = [r for r in read_log_records(tmp_path) if r["event"] == "job_finished"]
    assert len(finished) == 1
    log = finished[0]
    assert log["run_id"] == str(outcome.run_id)
    assert log["job_name"] == "example.heartbeat"
    assert log["status"] == "succeeded"
    assert log["started_at"] == "2026-12-10T21:30:00+00:00"
    assert log["finished_at"] == "2026-12-10T21:30:01.500000+00:00"
    assert log["duration_ms"] == 1500
    assert log["items_processed"] == 4


def test_job_logs_inherit_run_id(tmp_path: Path) -> None:
    configure_logging(tmp_path, "DEBUG")
    repo = InMemoryJobRunRepository()
    outcome = make_runner(repo).run("example.heartbeat", example_heartbeat, {"items": "2"})
    item_logs = [r for r in read_log_records(tmp_path) if r["event"] == "example_item_processed"]
    assert [r["item_index"] for r in item_logs] == [0, 1]
    assert all(r["run_id"] == str(outcome.run_id) for r in item_logs)


def test_failing_job_is_recorded_as_failed(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    repo = InMemoryJobRunRepository()

    def broken(ctx: JobContext) -> JobResult:
        raise RuntimeError("fonte fora do ar")

    outcome = make_runner(repo).run("broken", broken)

    assert outcome.status is JobStatus.FAILED
    assert outcome.error_type == "RuntimeError"
    assert outcome.run_id is not None
    record = repo.get(outcome.run_id)
    assert record is not None
    assert record.status == "failed"
    assert record.error_message == "fonte fora do ar"
    assert record.items_processed is None
    assert record.finished_at is not None
    logs = [r for r in read_log_records(tmp_path) if r["event"] == "job_finished"]
    assert logs[0]["status"] == "failed"
    assert logs[0]["level"] == "error"
    assert "exception" in logs[0]


def test_invalid_job_result_is_a_failure() -> None:
    repo = InMemoryJobRunRepository()

    def negative(ctx: JobContext) -> JobResult:
        return JobResult(items_processed=-1)

    def wrong_type(ctx: JobContext) -> JobResult:
        return 3  # type: ignore[return-value]

    assert make_runner(repo).run("neg", negative).error_type == "ValueError"
    assert make_runner(repo).run("wrong", wrong_type).error_type == "TypeError"


def test_interrupt_is_recorded_and_propagated() -> None:
    repo = InMemoryJobRunRepository()

    def interrupted(ctx: JobContext) -> JobResult:
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        make_runner(repo).run("interrupted", interrupted)
    (record,) = repo.records.values()
    assert record.status == "failed"
    assert record.error_type == "KeyboardInterrupt"


def test_locked_job_ends_without_effect(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    repo = InMemoryJobRunRepository()
    lock = InMemoryLock()
    calls: list[str] = []

    def job(ctx: JobContext) -> JobResult:
        calls.append("ran")
        return JobResult(items_processed=1)

    with lock.hold("example.heartbeat") as handle:
        assert handle.acquired
        outcome = make_runner(repo, lock).run("example.heartbeat", job)

    assert outcome.status is JobStatus.SKIPPED_LOCKED
    assert outcome.run_id is None
    assert calls == []
    assert repo.records == {}
    assert any(r["event"] == "job_skipped_locked" for r in read_log_records(tmp_path))


def test_lock_is_released_after_run_and_after_failure() -> None:
    repo = InMemoryJobRunRepository()
    lock = InMemoryLock()
    runner = make_runner(repo, lock)

    def broken(ctx: JobContext) -> JobResult:
        raise RuntimeError("x")

    assert runner.run("j", broken).status is JobStatus.FAILED
    assert runner.run("j", example_heartbeat).status is JobStatus.SUCCEEDED


def test_two_simultaneous_runs_only_one_processes() -> None:
    repo = InMemoryJobRunRepository()
    lock = InMemoryLock()
    started = threading.Event()
    release = threading.Event()

    def slow(ctx: JobContext) -> JobResult:
        started.set()
        assert release.wait(timeout=10)
        return JobResult(items_processed=1)

    results = []
    first = threading.Thread(target=lambda: results.append(make_runner(repo, lock).run("j", slow)))
    first.start()
    assert started.wait(timeout=10)
    second = make_runner(repo, lock).run("j", slow)
    release.set()
    first.join(timeout=10)

    assert second.status is JobStatus.SKIPPED_LOCKED
    assert [r.status for r in results] == [JobStatus.SUCCEEDED]
    assert len(repo.records) == 1


def test_different_jobs_do_not_block_each_other() -> None:
    lock = InMemoryLock()
    with lock.hold("a") as a, lock.hold("b") as b:
        assert a.acquired and b.acquired
    with lock.hold("a") as again:
        assert again.acquired  # liberada ao sair do bloco


def test_runner_rejects_naive_clock() -> None:
    runner = JobRunner(
        InMemoryLock(),
        InMemoryJobRunRepository(),
        clock=lambda: datetime(2026, 12, 10),  # noqa: DTZ001
        runtime=dict,
    )
    with pytest.raises(NaiveDatetimeError):
        runner.run("j", example_heartbeat)


def test_in_memory_repository_rejects_invalid_transitions() -> None:
    repo = InMemoryJobRunRepository()
    run = make_runner(repo).run("j", example_heartbeat)
    assert run.run_id is not None
    with pytest.raises(RuntimeError):
        repo.start(run.run_id, "j", T0, {})
    with pytest.raises(RuntimeError):
        repo.finish(run.run_id, status="failed", finished_at=T0, duration_ms=0, items_processed=0)


def test_example_job_parameters() -> None:
    repo = InMemoryJobRunRepository()
    runner = make_runner(repo)
    assert runner.run("e", example_heartbeat).items_processed == 3
    assert runner.run("e", example_heartbeat, {"items": "0"}).items_processed == 0
    assert runner.run("e", example_heartbeat, {"items": "-1"}).status is JobStatus.FAILED
    assert runner.run("e", example_heartbeat, {"items": "x"}).status is JobStatus.FAILED


def test_registry_lookup() -> None:
    assert get_job("example.heartbeat") is example_heartbeat
    with pytest.raises(UnknownJobError, match="Job desconhecido"):
        get_job("nao.existe")


class FailingFinishRepository(InMemoryJobRunRepository):
    """Simula o banco caindo depois do início da execução."""

    def finish(self, *args: object, **kwargs: object) -> None:
        raise ConnectionError("banco caiu")


def test_success_with_persist_failure_still_logs_finish(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    repo = FailingFinishRepository()

    outcome = make_runner(repo).run("example.heartbeat", example_heartbeat, {"items": "2"})

    assert outcome.status is JobStatus.SUCCEEDED
    assert outcome.persisted is False
    events = [(r["event"], r.get("run_id")) for r in read_log_records(tmp_path)]
    names = [e for e, _ in events]
    # O log de fim vem ANTES da tentativa de gravação e não depende do banco.
    assert names.index("job_finished") < names.index("job_run_persist_failed")
    assert all(run_id == str(outcome.run_id) for _, run_id in events)


def test_job_failure_with_persist_failure_keeps_original_error(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    repo = FailingFinishRepository()

    def broken(ctx: JobContext) -> JobResult:
        raise RuntimeError("erro original do job")

    outcome = make_runner(repo).run("broken", broken)

    assert outcome.status is JobStatus.FAILED
    assert outcome.error_type == "RuntimeError"
    assert outcome.persisted is False
    (finished,) = [r for r in read_log_records(tmp_path) if r["event"] == "job_finished"]
    assert "erro original do job" in str(finished["exception"])
    assert finished["error_type"] == "RuntimeError"


def test_interrupt_with_persist_failure_still_propagates_interrupt() -> None:
    def interrupted(ctx: JobContext) -> JobResult:
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        make_runner(FailingFinishRepository()).run("i", interrupted)


def test_error_message_is_redacted_before_persisting(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    repo = InMemoryJobRunRepository()

    def leaky(ctx: JobContext) -> JobResult:
        raise RuntimeError("GET https://api.exemplo.com/v1?apikey=ABC123SECRETO&page=2 falhou")

    outcome = make_runner(repo).run("leaky", leaky)
    assert outcome.run_id is not None
    record = repo.get(outcome.run_id)
    assert record is not None and record.error_message is not None
    assert "ABC123SECRETO" not in record.error_message
    assert "page=2" in record.error_message
    log_text = (tmp_path / next(p.name for p in tmp_path.glob("*.jsonl"))).read_text("utf-8")
    assert "ABC123SECRETO" not in log_text


class LosingLock(InMemoryLock):
    """Trava que 'cai' durante o job (como a conexão da trava sendo derrubada)."""

    def __init__(self) -> None:
        super().__init__()
        self.handles: list[InMemoryLockHandle] = []

    @contextmanager
    def hold(self, job_name: str) -> Iterator[InMemoryLockHandle]:
        with super().hold(job_name) as handle:
            self.handles.append(handle)
            yield handle


def test_lost_lock_is_reported_but_result_kept(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    repo = InMemoryJobRunRepository()
    lock = LosingLock()

    def job(ctx: JobContext) -> JobResult:
        lock.handles[-1].lost = True
        return JobResult(items_processed=1)

    outcome = make_runner(repo, lock).run("j", job)
    assert outcome.status is JobStatus.SUCCEEDED
    assert outcome.lock_held_until_end is False
    assert outcome.persisted is True
    assert any(r["event"] == "job_lock_lost" for r in read_log_records(tmp_path))


def test_partial_failure_is_recorded_as_failed_with_details_and_redacted_message() -> None:
    from market_signals.jobs.lock import InMemoryLock
    from market_signals.jobs.repository import InMemoryJobRunRepository

    repo = InMemoryJobRunRepository()

    def job(ctx: JobContext) -> JobResult:
        return JobResult(
            items_processed=4,
            details={"new_candles": 4, "failed_assets": ["a"]},
            failure_message="falha em https://x.test/?token=" + "SEGREDO1",
        )

    outcome = JobRunner(InMemoryLock(), repo, runtime=dict).run("j", job)
    assert outcome.status is JobStatus.FAILED
    record = repo.get(outcome.run_id)  # type: ignore[arg-type]
    assert record is not None
    assert record.error_type == "PartialFailure"
    assert record.items_processed == 4
    assert record.details == {"new_candles": 4, "failed_assets": ["a"]}
    assert "SEGREDO1" not in (record.error_message or "")


def test_success_records_details_and_passes_engine_to_context() -> None:
    from market_signals.jobs.lock import InMemoryLock
    from market_signals.jobs.repository import InMemoryJobRunRepository

    repo = InMemoryJobRunRepository()
    seen: list[object] = []
    sentinel = object()

    def job(ctx: JobContext) -> JobResult:
        seen.append(ctx.engine)
        return JobResult(items_processed=1, details={"k": 1})

    runner = JobRunner(InMemoryLock(), repo, runtime=dict, engine=sentinel)  # type: ignore[arg-type]
    outcome = runner.run("j", job)
    assert seen == [sentinel]
    assert repo.get(outcome.run_id).details == {"k": 1}  # type: ignore[arg-type,union-attr]


def test_equities_job_is_registered_and_requires_database() -> None:
    import uuid as _uuid

    import structlog

    from market_signals.jobs.registry import JOBS

    job = JOBS["marketdata.equities_d1"]
    ctx = JobContext(_uuid.uuid4(), "marketdata.equities_d1", structlog.stdlib.get_logger("t"))
    with pytest.raises(RuntimeError, match="precisa do banco"):
        job(ctx)
