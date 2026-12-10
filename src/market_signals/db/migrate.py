"""Execução programática das migrações Alembic (CLI e testes)."""

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine

from market_signals.db.immutability import check_identifier
from market_signals.runtime import PROJECT_ROOT


def alembic_config(app_role: str) -> Config:
    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(PROJECT_ROOT / "migrations"))
    cfg.attributes["app_db_role"] = check_identifier(app_role)
    return cfg


def upgrade_head(engine: Engine, app_role: str) -> None:
    """Aplica todas as migrações pendentes usando o papel dono do schema."""
    cfg = alembic_config(app_role)
    with engine.connect() as conn:
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")
        conn.commit()


def downgrade_base(engine: Engine, app_role: str) -> None:
    cfg = alembic_config(app_role)
    with engine.connect() as conn:
        cfg.attributes["connection"] = conn
        command.downgrade(cfg, "base")
        conn.commit()
