"""Travas que impedem duas execuções simultâneas do mesmo job (RF-058).

Limite importante: a trava evita concorrência ACIDENTAL (ex.: Agendador disparando de novo
enquanto a execução anterior roda). Ela não é garantia absoluta: se a conexão da trava cair
no meio do job (reinício do PostgreSQL/Docker, rede), o servidor a libera e outra execução
pode começar. Por isso, toda tabela de dados e de sinais DEVE ser idempotente por chave
natural única (ex.: ativo + data + versão do modelo) com `INSERT ... ON CONFLICT DO NOTHING`
(ou verificação equivalente). Ver ADR-001, seção "Trava e idempotência".
"""

import hashlib
import threading
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from typing import Protocol

from sqlalchemy import Connection, Engine, text

from market_signals.logging_setup import get_logger

_log = get_logger("market_signals.jobs.lock")


class LockHandle(Protocol):
    @property
    def acquired(self) -> bool: ...

    def still_held(self) -> bool:
        """True se a trava continua válida (a sessão que a detém segue viva)."""
        ...


class JobLock(Protocol):
    def hold(self, job_name: str) -> AbstractContextManager[LockHandle]:
        """Tenta obter a trava sem esperar; o handle informa se obteve."""
        ...


def advisory_lock_key(job_name: str) -> int:
    """Chave bigint estável (mesmo valor em qualquer processo/plataforma) para o nome do job."""
    digest = hashlib.sha256(f"market_signals.job:{job_name}".encode()).digest()
    return int.from_bytes(digest[:8], byteorder="big", signed=True)


@dataclass
class PostgresLockHandle:
    acquired: bool
    connection: Connection | None = None
    backend_pid: int | None = None

    def still_held(self) -> bool:
        if not self.acquired or self.connection is None:
            return False
        try:
            self.connection.execute(text("SELECT 1"))
            self.connection.commit()
        except Exception:
            return False
        return True


class PostgresAdvisoryLock:
    """Trava de sessão do PostgreSQL (`pg_try_advisory_lock`) numa conexão dedicada.

    Se o processo morrer, a conexão cai e o PostgreSQL libera a trava sozinho, sem arquivo
    de trava órfão. Falha ao liberar (conexão já morta) é registrada e não propagada: nesse
    caso a trava já caiu junto com a sessão e o resultado do job não deve ser trocado.
    """

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @contextmanager
    def hold(self, job_name: str) -> Iterator[PostgresLockHandle]:
        key = advisory_lock_key(job_name)
        conn = self._engine.connect()
        try:
            row = conn.execute(
                text("SELECT pg_try_advisory_lock(:k), pg_backend_pid()"), {"k": key}
            ).one()
            conn.commit()
        except BaseException:
            _close_quietly(conn, job_name)
            raise
        handle = PostgresLockHandle(bool(row[0]), conn, int(row[1]))
        try:
            yield handle
        finally:
            if handle.acquired:
                _unlock_quietly(conn, key, job_name)
            _close_quietly(conn, job_name)


def _unlock_quietly(conn: Connection, key: int, job_name: str) -> None:
    try:
        conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": key})
        conn.commit()
    except Exception as exc:
        _log.warning(
            "job_lock_release_failed",
            job_name=job_name,
            error_type=type(exc).__name__,
            reason="conexão da trava perdida; o servidor já liberou a trava",
        )
        conn.invalidate()


def _close_quietly(conn: Connection, job_name: str) -> None:
    try:
        conn.close()
    except Exception as exc:
        _log.warning("job_lock_close_failed", job_name=job_name, error_type=type(exc).__name__)


@dataclass
class InMemoryLockHandle:
    acquired: bool
    lost: bool = field(default=False)

    def still_held(self) -> bool:
        return self.acquired and not self.lost


class InMemoryLock:
    """Trava em memória, para testes unitários e execução sem banco no mesmo processo."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._held: set[str] = set()

    @contextmanager
    def hold(self, job_name: str) -> Iterator[InMemoryLockHandle]:
        with self._guard:
            acquired = job_name not in self._held
            if acquired:
                self._held.add(job_name)
        handle = InMemoryLockHandle(acquired)
        try:
            yield handle
        finally:
            if acquired:
                with self._guard:
                    self._held.discard(job_name)
