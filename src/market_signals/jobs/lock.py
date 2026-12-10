"""Travas que impedem duas execuções simultâneas do mesmo job (RF-058)."""

import hashlib
import threading
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from typing import Protocol

from sqlalchemy import Engine, text


class JobLock(Protocol):
    def hold(self, job_name: str) -> AbstractContextManager[bool]:
        """Tenta obter a trava sem esperar; produz True se obteve, False se já está em uso."""
        ...


def advisory_lock_key(job_name: str) -> int:
    """Chave bigint estável (mesmo valor em qualquer processo/plataforma) para o nome do job."""
    digest = hashlib.sha256(f"market_signals.job:{job_name}".encode()).digest()
    return int.from_bytes(digest[:8], byteorder="big", signed=True)


class PostgresAdvisoryLock:
    """Trava de sessão do PostgreSQL (`pg_try_advisory_lock`).

    A trava fica presa a uma conexão dedicada: se o processo morrer, a conexão cai e o
    PostgreSQL libera a trava sozinho, sem arquivo de trava órfão.
    """

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    @contextmanager
    def hold(self, job_name: str) -> Iterator[bool]:
        key = advisory_lock_key(job_name)
        with self._engine.connect() as conn:
            acquired = bool(
                conn.execute(text("SELECT pg_try_advisory_lock(:k)"), {"k": key}).scalar_one()
            )
            conn.commit()
            try:
                yield acquired
            finally:
                if acquired:
                    conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": key})
                    conn.commit()


class InMemoryLock:
    """Trava em memória, para testes unitários e execução sem banco no mesmo processo."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._held: set[str] = set()

    @contextmanager
    def hold(self, job_name: str) -> Iterator[bool]:
        with self._guard:
            acquired = job_name not in self._held
            if acquired:
                self._held.add(job_name)
        try:
            yield acquired
        finally:
            if acquired:
                with self._guard:
                    self._held.discard(job_name)
