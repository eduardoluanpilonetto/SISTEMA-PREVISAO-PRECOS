"""Subida da interface: `market-signals web` (Uvicorn, padrão 127.0.0.1:8000)."""

from fastapi import FastAPI

from market_signals.config import Settings
from market_signals.db.engine import build_engine
from market_signals.logging_setup import get_logger
from market_signals.universe import Universe, default_universe
from market_signals.web.app import WebConfig, create_app
from market_signals.web.read_model import MarketReader, NoDataReader, SqlReader


def source_display_names(universe: Universe) -> dict[str, str]:
    """Nomes das fontes para a barra superior, com a nota provisória quando exigida (US-095)."""
    return {s.id: s.display_name for s in universe.sources.values()}


def build_app(settings: Settings) -> FastAPI:
    config = WebConfig(
        host=settings.web_host,
        port=settings.web_port,
        allowed_hosts=tuple(h.strip() for h in settings.web_allowed_hosts.split(",") if h.strip()),
    )
    universe = default_universe()
    reader: MarketReader
    if settings.database_url is not None and settings.database_url.get_secret_value():
        engine = build_engine(settings.database_url.get_secret_value())
        reader = SqlReader(engine, source_display_names(universe))
    else:
        get_logger("market_signals.web").warning(
            "web_without_database",
            reason="SINAIS_DATABASE_URL não definida: a interface mostra o banco como vazio",
        )
        reader = NoDataReader()
    return create_app(config, reader, universe)


def serve(settings: Settings) -> None:  # pragma: no cover - laço do servidor, testado à mão
    import uvicorn

    app = build_app(settings)
    uvicorn.run(app, host=settings.web_host, port=settings.web_port, log_config=None)
