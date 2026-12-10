"""Executor de jobs ponta a ponta no PostgreSQL: registro, logs e trava entre processos."""

import os
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from sqlalchemy import text

from market_signals.jobs.lock import PostgresAdvisoryLock, PostgresLockHandle
from market_signals.jobs.registry import example_heartbeat
from market_signals.jobs.repository import SqlJobRunRepository
from market_signals.jobs.runner import JobContext, JobResult, JobRunner, JobStatus
from market_signals.logging_setup import configure_logging
from tests.conftest import DbHandle, read_log_records

pytestmark = pytest.mark.db


def _runner(db: DbHandle) -> JobRunner:
    return JobRunner(PostgresAdvisoryLock(db.app_engine), SqlJobRunRepository(db.app_engine))


def test_example_job_writes_run_record_and_structured_log(
    migrated_db: DbHandle, tmp_path: Path
) -> None:
    configure_logging(tmp_path)
    outcome = _runner(migrated_db).run("example.heartbeat", example_heartbeat, {"items": "7"})

    assert outcome.status is JobStatus.SUCCEEDED
    assert outcome.run_id is not None
    record = SqlJobRunRepository(migrated_db.app_engine).get(outcome.run_id)
    assert record is not None
    assert record.status == "succeeded"
    assert record.items_processed == 7
    assert record.finished_at is not None and record.finished_at >= record.started_at
    assert record.duration_ms == outcome.duration_ms
    assert record.runtime["python_version"].startswith("3.12")
    assert record.runtime["lockfile_sha256"]

    (log,) = [r for r in read_log_records(tmp_path) if r["event"] == "job_finished"]
    assert log["run_id"] == str(outcome.run_id)
    for key in ("started_at", "finished_at", "duration_ms", "status", "items_processed"):
        assert key in log
    assert str(log["started_at"]).endswith("+00:00")


def test_failed_job_is_recorded_in_database(migrated_db: DbHandle) -> None:
    def broken(ctx: JobContext) -> JobResult:
        raise RuntimeError("falha simulada")

    outcome = _runner(migrated_db).run("broken.job", broken)
    assert outcome.run_id is not None
    record = SqlJobRunRepository(migrated_db.app_engine).get(outcome.run_id)
    assert record is not None
    assert (record.status, record.error_type, record.error_message) == (
        "failed",
        "RuntimeError",
        "falha simulada",
    )


def test_two_simultaneous_runs_only_one_processes(migrated_db: DbHandle) -> None:
    started = threading.Event()
    release = threading.Event()

    def slow(ctx: JobContext) -> JobResult:
        started.set()
        assert release.wait(timeout=30)
        return JobResult(items_processed=1)

    results = []
    first = threading.Thread(
        target=lambda: results.append(_runner(migrated_db).run("concurrency.job", slow))
    )
    first.start()
    assert started.wait(timeout=30)
    second = _runner(migrated_db).run("concurrency.job", slow)
    release.set()
    first.join(timeout=30)

    assert second.status is JobStatus.SKIPPED_LOCKED
    assert [r.status for r in results] == [JobStatus.SUCCEEDED]
    with migrated_db.app_engine.connect() as conn:
        count = conn.execute(
            text("SELECT count(*) FROM job_runs WHERE job_name = 'concurrency.job'")
        ).scalar_one()
    assert count == 1
    # Depois de liberada, a trava pode ser obtida de novo.
    assert _runner(migrated_db).run("concurrency.job", slow).status is JobStatus.SUCCEEDED


def test_lock_blocks_across_processes_via_cli(migrated_db: DbHandle, tmp_path: Path) -> None:
    env = {
        **os.environ,
        "SINAIS_DATABASE_URL": migrated_db.app_url,
        "SINAIS_LOG_DIR": str(tmp_path),
        "PYTHONUTF8": "1",
    }
    job = "example.heartbeat"
    with migrated_db.app_engine.connect() as conn:
        before = conn.execute(
            text("SELECT count(*) FROM job_runs WHERE job_name = :j"), {"j": job}
        ).scalar_one()

    proc = subprocess.Popen(  # noqa: S603 - comando fixo do próprio projeto
        [
            sys.executable,
            "-m",
            "market_signals",
            "jobs",
            "run",
            job,
            "--param",
            "items=2",
            "--param",
            "sleep_seconds=4",
        ],
        cwd=tmp_path,
        env=env,
    )
    try:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            with migrated_db.app_engine.connect() as conn:
                running = conn.execute(
                    text("SELECT count(*) FROM job_runs WHERE job_name = :j AND status='running'"),
                    {"j": job},
                ).scalar_one()
            if running:
                break
            time.sleep(0.1)
        else:
            pytest.fail("O processo filho não iniciou o job a tempo.")

        second = _runner(migrated_db).run(job, example_heartbeat)
        assert second.status is JobStatus.SKIPPED_LOCKED
    finally:
        assert proc.wait(timeout=60) == 0

    with migrated_db.app_engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT status, items_processed FROM job_runs WHERE job_name = :j "
                "ORDER BY started_at"
            ),
            {"j": job},
        ).all()
    assert len(rows) == before + 1
    assert tuple(rows[-1]) == ("succeeded", 2)


def test_lock_is_released_when_connection_dies(migrated_db: DbHandle) -> None:
    """Processo que morre (conexão cai) não deixa trava órfã."""
    from market_signals.jobs.lock import advisory_lock_key

    key = advisory_lock_key("orphan.job")
    conn = migrated_db.app_engine.raw_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT pg_try_advisory_lock(%s)", (key,))
    assert cursor.fetchone()[0] is True
    conn.invalidate()  # fecha a conexão física sem liberar a trava explicitamente

    # O servidor libera a trava de forma assíncrona ao notar o fim da sessão: tenta por até 10 s.
    deadline = time.monotonic() + 10
    outcome = _runner(migrated_db).run("orphan.job", example_heartbeat)
    while outcome.status is JobStatus.SKIPPED_LOCKED and time.monotonic() < deadline:
        time.sleep(0.2)
        outcome = _runner(migrated_db).run("orphan.job", example_heartbeat)
    assert outcome.status is JobStatus.SUCCEEDED


def test_lock_connection_lost_during_job_is_reported_without_crashing(
    migrated_db: DbHandle, tmp_path: Path
) -> None:
    """Achado 3: a conexão da trava cai no meio do job (reinício do banco, rede).

    O resultado do job é mantido e gravado, a perda é registrada (job_lock_lost) e a falha ao
    liberar a trava numa conexão morta não troca o resultado nem derruba o processo.
    """
    configure_logging(tmp_path)
    pids: list[int] = []

    class SpyingLock(PostgresAdvisoryLock):
        @contextmanager
        def hold(self, job_name: str) -> Iterator[PostgresLockHandle]:
            with super().hold(job_name) as handle:
                assert handle.backend_pid is not None
                pids.append(handle.backend_pid)
                yield handle

    lock = SpyingLock(migrated_db.app_engine)
    runner = JobRunner(lock, SqlJobRunRepository(migrated_db.app_engine))

    def job(ctx: JobContext) -> JobResult:
        with migrated_db.app_engine.connect() as conn:
            assert conn.execute(
                text("SELECT pg_terminate_backend(:pid)"), {"pid": pids[-1]}
            ).scalar_one()
        return JobResult(items_processed=3)

    outcome = runner.run("lost.lock.job", job)

    assert outcome.status is JobStatus.SUCCEEDED
    assert outcome.lock_held_until_end is False
    assert outcome.persisted is True
    events = [r["event"] for r in read_log_records(tmp_path)]
    assert "job_lock_lost" in events
    assert "job_finished" in events
    record = SqlJobRunRepository(migrated_db.app_engine).get(outcome.run_id)  # type: ignore[arg-type]
    assert record is not None and record.status == "succeeded"
    # Depois disso, a trava está livre para a próxima execução.
    assert _runner(migrated_db).run("lost.lock.job", example_heartbeat).status is (
        JobStatus.SUCCEEDED
    )
