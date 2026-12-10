"""Ambiente do Alembic: URL e papel da aplicação vêm da configuração (variáveis de ambiente)."""

from alembic import context
from sqlalchemy import Connection

from market_signals.config import get_settings, require_secret
from market_signals.db.engine import build_engine
from market_signals.db.schema import metadata

config = context.config


def _app_role() -> str:
    role = config.attributes.get("app_db_role") or context.get_x_argument(as_dictionary=True).get(
        "app_role"
    )
    role = role or get_settings().app_db_role
    config.attributes["app_db_role"] = role
    return str(role)


def _run(connection: Connection) -> None:
    _app_role()
    context.configure(
        connection=connection, target_metadata=metadata, transaction_per_migration=True
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connection = config.attributes.get("connection")
    if connection is not None:
        _run(connection)
        return
    url = require_secret(get_settings().migrations_database_url, "SINAIS_MIGRATIONS_DATABASE_URL")
    engine = build_engine(url, pool_size=1)
    try:
        with engine.connect() as conn:
            _run(conn)
            conn.commit()
    finally:
        engine.dispose()


if context.is_offline_mode():
    raise RuntimeError("Modo offline não suportado; rode as migrações contra um banco.")
run_migrations_online()
