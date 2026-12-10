"""Fundação: permissões do papel da aplicação, função de imutabilidade e tabela job_runs.

Revision ID: 0001
Revises:
Create Date: 2026-12-10
"""

from collections.abc import Sequence

from alembic import op

from market_signals.db.immutability import check_identifier

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _app_role() -> str:
    return check_identifier(str(op.get_context().config.attributes["app_db_role"]))


def upgrade() -> None:
    role = _app_role()
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '{role}') THEN
                RAISE EXCEPTION 'Papel da aplicação "{role}" não existe. Crie-o antes (README).';
            END IF;
        END
        $$;
        """
    )
    # O papel da aplicação não cria nem altera objetos: só DML, concedido por padrão
    # nas tabelas criadas pelas migrações. Tabelas imutáveis revogam UPDATE/DELETE.
    op.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
    op.execute(f"GRANT USAGE ON SCHEMA public TO {role}")
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {role}"
    )
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO {role}"
    )

    op.execute(
        """
        CREATE FUNCTION forbid_mutation() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Tabela % é imutável: % não permitido.', TG_TABLE_NAME, TG_OP
                USING ERRCODE = 'insufficient_privilege';
        END
        $$;
        """
    )

    op.execute(
        """
        CREATE TABLE job_runs (
            run_id          uuid PRIMARY KEY,
            job_name        varchar(100) NOT NULL,
            status          varchar(20)  NOT NULL,
            started_at      timestamptz  NOT NULL,
            finished_at     timestamptz,
            duration_ms     bigint,
            items_processed integer,
            error_type      varchar(200),
            error_message   text,
            runtime         jsonb        NOT NULL,
            CONSTRAINT ck_job_runs_status CHECK (status IN ('running', 'succeeded', 'failed')),
            CONSTRAINT ck_job_runs_finished CHECK ((status = 'running') = (finished_at IS NULL)),
            CONSTRAINT ck_job_runs_duration CHECK (duration_ms IS NULL OR duration_ms >= 0),
            CONSTRAINT ck_job_runs_items CHECK (items_processed IS NULL OR items_processed >= 0)
        )
        """
    )
    op.execute("CREATE INDEX ix_job_runs_job_name_started_at ON job_runs (job_name, started_at)")
    # Histórico de execuções não é apagado pela aplicação (RNF-013).
    op.execute(f"REVOKE DELETE, TRUNCATE ON job_runs FROM {role}")


def downgrade() -> None:
    role = _app_role()
    op.execute("DROP TABLE job_runs")
    op.execute("DROP FUNCTION forbid_mutation()")
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE USAGE, SELECT ON SEQUENCES FROM {role}"
    )
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f"REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM {role}"
    )
    op.execute(f"REVOKE USAGE ON SCHEMA public FROM {role}")
