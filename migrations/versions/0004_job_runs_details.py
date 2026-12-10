"""job_runs.details: resumo específico de cada execução (US-094).

Ex.: candles novos, versões novas, ativos com falha e hash da configuração do universo.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-10
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE job_runs ADD COLUMN details jsonb")


def downgrade() -> None:
    op.execute("ALTER TABLE job_runs DROP COLUMN details")
