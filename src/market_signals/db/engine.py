"""Criação de engines SQLAlchemy. Toda sessão de banco opera com timezone=UTC."""

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url

from market_signals.config import ConfigurationError
from market_signals.db.adapters import register_strict_datetime

CONNECT_TIMEOUT_SECONDS = 10


def normalize_url(url: str) -> str:
    """Garante o driver psycopg 3 (aceita 'postgresql://' e 'postgres://')."""
    parsed = make_url(url)
    if parsed.drivername in {"postgresql", "postgres"}:
        parsed = parsed.set(drivername="postgresql+psycopg")
    if parsed.drivername != "postgresql+psycopg":
        raise ConfigurationError("Apenas PostgreSQL com driver psycopg é suportado.")
    return parsed.render_as_string(hide_password=False)


def build_engine(url: str, *, pool_size: int = 5) -> Engine:
    engine = create_engine(
        normalize_url(url),
        pool_size=pool_size,
        pool_pre_ping=True,
        connect_args={
            "options": "-c timezone=UTC",
            "application_name": "market_signals",
            "connect_timeout": CONNECT_TIMEOUT_SECONDS,
        },
    )
    event.listen(engine, "connect", register_strict_datetime)
    return engine
