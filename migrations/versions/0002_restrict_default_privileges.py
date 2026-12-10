"""Fecha os privilégios padrão: tabelas novas dão ao papel da aplicação só SELECT e INSERT.

UPDATE (e, raramente, DELETE) passa a ser concedido tabela a tabela, de forma explícita, na
migração que cria a tabela. Tabelas imutáveis seguem `append_only_ddl` e o registro
`IMMUTABLE_TABLES` (achado 2 da revisão da US-001).

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-10
"""

from collections.abc import Sequence

from alembic import op

from market_signals.db.immutability import check_identifier

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _app_role() -> str:
    return check_identifier(str(op.get_context().config.attributes["app_db_role"]))


def upgrade() -> None:
    role = _app_role()
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE UPDATE, DELETE ON TABLES FROM {role}"
    )
    # job_runs é mutável por desenho (início -> fim): UPDATE explícito; DELETE já revogado.
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON job_runs TO {role}")


def downgrade() -> None:
    role = _app_role()
    op.execute(
        f"ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT UPDATE, DELETE ON TABLES TO {role}"
    )
