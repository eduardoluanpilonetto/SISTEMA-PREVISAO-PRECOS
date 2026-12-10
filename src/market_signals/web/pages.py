"""Telas com dados reais (US-096 a US-098). As demais seções ficam em construção/estado vazio."""

import time
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from market_signals.logging_setup import get_logger
from market_signals.universe import Asset, Universe
from market_signals.web.app import render
from market_signals.web.asset_views import build_asset_row, build_asset_rows, chart_payload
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


def _find_asset(request: Request, asset_id: str) -> Asset | None:
    return next((a for a in _universe(request).displayable_assets() if a.id == asset_id), None)


def _asset_or_404(request: Request, asset_id: str) -> Asset:
    asset = _find_asset(request, asset_id)
    if asset is None:
        raise HTTPException(404, "Ativo não cadastrado no universo.")
    return asset


def _chart_data(request: Request, asset: Asset) -> dict[str, Any]:
    started = time.perf_counter()
    source = _universe(request).source(asset.primary_source)
    candles = _reader(request).all_candles(asset.id, source.id)
    payload = chart_payload(asset, source, candles)
    get_logger("market_signals.web").info(
        "chart_data_loaded",
        asset_id=asset.id,
        candles=len(candles),
        duration_ms=round((time.perf_counter() - started) * 1000, 1),
    )
    return payload


def asset_detail_page(request: Request, asset_id: str) -> Response:
    asset = _find_asset(request, asset_id)
    if asset is None:
        response = render(request, "not_found.html", SECTIONS_BY_SLUG["ativos"], {})
        response.status_code = 404
        return response
    row = build_asset_row(_universe(request), _reader(request), asset)
    context = {"row": row, "chart": _chart_data(request, asset)}
    return render(request, "asset_detail.html", SECTIONS_BY_SLUG["ativos"], context)


def asset_candles_api(request: Request, asset_id: str) -> JSONResponse:
    return JSONResponse(_chart_data(request, _asset_or_404(request, asset_id)))


def register(app: FastAPI) -> set[str]:
    """Registra as telas implementadas e devolve os slugs de seção que elas cobrem."""
    html = {"methods": ["GET"], "response_class": HTMLResponse}
    app.add_api_route("/ativos", assets_page, **html)  # type: ignore[arg-type]
    app.add_api_route("/ativos/{asset_id}", asset_detail_page, **html)  # type: ignore[arg-type]
    app.add_api_route("/api/ativos/{asset_id}/candles", asset_candles_api, methods=["GET"])
    return {"ativos"}
