"""Definição (SQLAlchemy Core) das tabelas criadas pelas migrações Alembic.

A fonte da verdade do schema são as migrações em `migrations/versions`; este módulo
espelha as tabelas para consultas tipadas. Um teste garante que os dois não divergem.
"""

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB

from market_signals.db.types import UTCDateTime

metadata = MetaData()

JOB_STATUSES = ("running", "succeeded", "failed")

job_runs = Table(
    "job_runs",
    metadata,
    Column("run_id", Uuid, primary_key=True),
    Column("job_name", String(100), nullable=False),
    Column("status", String(20), nullable=False),
    Column("started_at", UTCDateTime, nullable=False),
    Column("finished_at", UTCDateTime, nullable=True),
    Column("duration_ms", BigInteger, nullable=True),
    Column("items_processed", Integer, nullable=True),
    Column("error_type", String(200), nullable=True),
    Column("error_message", Text, nullable=True),
    Column("runtime", JSONB, nullable=False),
    CheckConstraint("status IN ('running', 'succeeded', 'failed')", name="ck_job_runs_status"),
    CheckConstraint("(status = 'running') = (finished_at IS NULL)", name="ck_job_runs_finished"),
    Index("ix_job_runs_job_name_started_at", "job_name", "started_at"),
)
