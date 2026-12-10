"""Criação de engines SQLAlchemy. Toda sessão de banco opera com timezone=UTC."""

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url


def normalize_url(url: str) -> str:
    """Garante o driver psycopg 3 (aceita 'postgresql://' e 'postgres://')."""
    parsed = make_url(url)
    if parsed.drivername in {"postgresql", "postgres"}:
        parsed = parsed.set(drivername="postgresql+psycopg")
    if parsed.drivername != "postgresql+psycopg":
        raise ValueError("Apenas PostgreSQL com driver psycopg é suportado.")
    return parsed.render_as_string(hide_password=False)


CONNECT_TIMEOUT_SECONDS = 10


def build_engine(url: str, *, pool_size: int = 5) -> Engine:
    return create_engine(
        normalize_url(url),
        pool_size=pool_size,
        pool_pre_ping=True,
        connect_args={
            "options": "-c timezone=UTC",
            "application_name": "market_signals",
            "connect_timeout": CONNECT_TIMEOUT_SECONDS,
        },
    )
