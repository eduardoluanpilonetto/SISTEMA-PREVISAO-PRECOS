"""Definição (SQLAlchemy Core) das tabelas criadas pelas migrações Alembic.

A fonte da verdade do schema são as migrações em `migrations/versions`; este módulo
espelha as tabelas para consultas tipadas. Um teste garante que os dois não divergem.
"""

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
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
    Column("details", JSONB, nullable=True),
    CheckConstraint("status IN ('running', 'succeeded', 'failed')", name="ck_job_runs_status"),
    CheckConstraint("(status = 'running') = (finished_at IS NULL)", name="ck_job_runs_finished"),
    Index("ix_job_runs_job_name_started_at", "job_name", "started_at"),
)

DAY_BASES = ("b3_session", "utc_day")
VALIDATION_STATUSES = ("valid", "quarantined")

# Somente-inserção (IMMUTABLE_TABLES). Preços em numeric sem escala: precisão da fonte (RNF-007).
candle_versions = Table(
    "candle_versions",
    metadata,
    Column("id", BigInteger, primary_key=True),
    Column("asset_id", String(64), nullable=False),
    Column("source_id", String(64), nullable=False),
    Column("session_date", Date, nullable=False),
    Column("day_basis", String(16), nullable=False),
    Column("version", Integer, nullable=False),
    Column("source_symbol", String(32), nullable=False),
    Column("quote_currency", String(10), nullable=False),
    Column("open", Numeric(asdecimal=True), nullable=False),
    Column("high", Numeric(asdecimal=True), nullable=False),
    Column("low", Numeric(asdecimal=True), nullable=False),
    Column("close", Numeric(asdecimal=True), nullable=False),
    Column("volume", Numeric(asdecimal=True), nullable=False),
    Column("quote_volume", Numeric(asdecimal=True), nullable=True),
    Column("available_at", UTCDateTime, nullable=False),
    Column("available_at_approximate", Boolean, nullable=False),
    Column("collected_at", UTCDateTime, nullable=False),
    Column("run_id", Uuid, ForeignKey("job_runs.run_id"), nullable=True),
    Column("content_sha256", String(64), nullable=False),
    UniqueConstraint(
        "asset_id", "source_id", "session_date", "version", name="uq_candle_versions_natural"
    ),
)

candle_validations = Table(
    "candle_validations",
    metadata,
    Column("id", BigInteger, primary_key=True),
    Column("candle_version_id", BigInteger, ForeignKey("candle_versions.id"), nullable=False),
    Column("status", String(16), nullable=False),
    Column("reason", Text, nullable=False),
    Column("decided_at", UTCDateTime, nullable=False),
    Column("decided_by", String(100), nullable=False),
)
