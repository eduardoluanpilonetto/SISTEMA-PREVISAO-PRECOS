"""Subida da interface: `market-signals web` (Uvicorn, padrão 127.0.0.1:8000)."""

from fastapi import FastAPI

from market_signals.config import Settings
from market_signals.universe import default_universe
from market_signals.web.app import WebConfig, create_app
from market_signals.web.read_model import NoDataReader


def build_app(settings: Settings) -> FastAPI:
    config = WebConfig(host=settings.web_host, port=settings.web_port)
    return create_app(config, NoDataReader(), default_universe())


def serve(settings: Settings) -> None:  # pragma: no cover - laço do servidor, testado à mão
    import uvicorn

    app = build_app(settings)
    uvicorn.run(app, host=settings.web_host, port=settings.web_port, log_config=None)
