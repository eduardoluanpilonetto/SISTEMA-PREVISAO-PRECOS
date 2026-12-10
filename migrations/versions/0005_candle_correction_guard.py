"""Guarda contra correção retroativa em candle_versions (achado 1 do parecer M1A, RN-006).

Uma versão > 1 de um candle (correção) só passa a existir quando foi coletada: o banco recusa
qualquer versão nova com `available_at` aproximado, anterior ao `collected_at` ou anterior ao
`available_at` da versão anterior. Assim nenhum chamador (inclusive SQL manual com o papel da
aplicação) consegue tornar uma correção visível antes de ter sido conhecida.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-10
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION guard_candle_correction() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            previous_available_at timestamptz;
        BEGIN
            IF NEW.version = 1 THEN
                RETURN NEW;
            END IF;
            SELECT available_at INTO previous_available_at
            FROM candle_versions
            WHERE asset_id = NEW.asset_id AND source_id = NEW.source_id
              AND session_date = NEW.session_date AND version = NEW.version - 1;
            IF NOT FOUND THEN
                RAISE EXCEPTION 'versão % sem a versão anterior', NEW.version
                    USING ERRCODE = 'check_violation';
            END IF;
            IF NEW.available_at_approximate
               OR NEW.available_at < NEW.collected_at
               OR NEW.available_at < previous_available_at THEN
                RAISE EXCEPTION
                    'correção retroativa recusada: available_at da versão % deve ser a coleta',
                    NEW.version
                    USING ERRCODE = 'check_violation';
            END IF;
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER candle_versions_guard_correction BEFORE INSERT ON candle_versions "
        "FOR EACH ROW EXECUTE FUNCTION guard_candle_correction()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER candle_versions_guard_correction ON candle_versions")
    op.execute("DROP FUNCTION guard_candle_correction()")
