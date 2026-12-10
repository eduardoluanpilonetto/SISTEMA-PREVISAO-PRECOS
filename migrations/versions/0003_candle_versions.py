"""Candles D1 ponto no tempo, versionados e somente-inserção (US-008; RN-002, RN-006, RF-008).

- `candle_versions`: cada linha é uma versão de um candle (ativo, fonte, dia). Correção = nova
  versão; a anterior continua armazenada. `available_at` registra quando o sistema passou a
  conhecer a versão (marcado `available_at_approximate` na carga histórica).
- `candle_validations`: decisões de validação (US-010) sobre versões, também somente-inserção.
  Sem decisão, a versão está "não validada" e não aparece na consulta de dados válidos.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-10
"""

from collections.abc import Sequence

from alembic import op

from market_signals.db.immutability import append_only_ddl, check_identifier

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _app_role() -> str:
    return check_identifier(str(op.get_context().config.attributes["app_db_role"]))


def upgrade() -> None:
    role = _app_role()
    op.execute(
        """
        CREATE TABLE candle_versions (
            id                       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            asset_id                 varchar(64)  NOT NULL,
            source_id                varchar(64)  NOT NULL,
            session_date             date         NOT NULL,
            day_basis                varchar(16)  NOT NULL,
            version                  integer      NOT NULL,
            source_symbol            varchar(32)  NOT NULL,
            quote_currency           varchar(10)  NOT NULL,
            open                     numeric      NOT NULL,
            high                     numeric      NOT NULL,
            low                      numeric      NOT NULL,
            close                    numeric      NOT NULL,
            volume                   numeric      NOT NULL,
            quote_volume             numeric,
            available_at             timestamptz  NOT NULL,
            available_at_approximate boolean      NOT NULL,
            collected_at             timestamptz  NOT NULL,
            run_id                   uuid REFERENCES job_runs (run_id),
            content_sha256           char(64)     NOT NULL,
            CONSTRAINT uq_candle_versions_natural
                UNIQUE (asset_id, source_id, session_date, version),
            CONSTRAINT ck_candle_versions_day_basis CHECK (day_basis IN ('b3_session', 'utc_day')),
            CONSTRAINT ck_candle_versions_version CHECK (version >= 1),
            CONSTRAINT ck_candle_versions_available CHECK (available_at <= collected_at)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_candle_versions_asof "
        "ON candle_versions (asset_id, source_id, session_date, available_at)"
    )
    for ddl in append_only_ddl("candle_versions", role):
        op.execute(ddl)

    op.execute(
        """
        CREATE TABLE candle_validations (
            id                bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            candle_version_id bigint       NOT NULL REFERENCES candle_versions (id),
            status            varchar(16)  NOT NULL,
            reason            text         NOT NULL,
            decided_at        timestamptz  NOT NULL,
            decided_by        varchar(100) NOT NULL,
            CONSTRAINT ck_candle_validations_status CHECK (status IN ('valid', 'quarantined')),
            CONSTRAINT ck_candle_validations_reason CHECK (length(btrim(reason)) > 0)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_candle_validations_version "
        "ON candle_validations (candle_version_id, decided_at, id)"
    )
    for ddl in append_only_ddl("candle_validations", role):
        op.execute(ddl)


def downgrade() -> None:
    # Gatilhos de imutabilidade bloqueiam TRUNCATE, não DROP: o downgrade só é usado em testes.
    op.execute("DROP TABLE candle_validations")
    op.execute("DROP TABLE candle_versions")
