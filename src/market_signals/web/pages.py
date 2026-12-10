"""Telas com dados reais (US-096 a US-098). As demais seções ficam em construção/estado vazio."""

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response

from market_signals.universe import Universe
from market_signals.web.app import render
from market_signals.web.asset_views import build_asset_rows
from market_signals.web.read_model import MarketReader
from market_signals.web.sections import SECTIONS_BY_SLUG


def _universe(request: Request) -> Universe:
    universe: Universe = request.app.state.universe
    return universe


def _reader(request: Request) -> MarketReader:
    reader: MarketReader = request.app.state.reader
    return reader


def assets_page(request: Request) -> Response:
    rows = build_asset_rows(_universe(request), _reader(request))
    return render(request, "assets.html", SECTIONS_BY_SLUG["ativos"], {"rows": rows})


def register(app: FastAPI) -> set[str]:
    """Registra as telas implementadas e devolve os slugs de seção que elas cobrem."""
    app.add_api_route("/ativos", assets_page, methods=["GET"], response_class=HTMLResponse)
    return {"ativos"}
