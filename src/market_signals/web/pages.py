"""Telas com dados reais (US-096 a US-098). As demais seções ficam em construção/estado vazio."""

import time
from typing import Any
from urllib.parse import urlencode

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response

from market_signals.logging_setup import get_logger
from market_signals.timeutils import utc_now
from market_signals.universe import Asset, Universe
from market_signals.web.app import render
from market_signals.web.asset_views import build_asset_row, build_asset_rows, chart_payload
from market_signals.web.empty_screens import SCREENS_BY_SLUG, EmptyScreen
from market_signals.web.formatting import format_elapsed
from market_signals.web.health_views import PENDING_BLOCKS, STATUS_LABELS, build_asset_health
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


def health_page(
    request: Request,
    job: str | None = None,
    status: str | None = None,
    page: int = Query(1, ge=1, le=1_000_000),
    page_size: int = Query(20, ge=1, le=200),
) -> Response:
    now = utc_now()
    reader = _reader(request)
    job = job or None
    status = status if status in STATUS_LABELS else None
    runs = reader.job_runs(job_name=job, status=status, page=page, page_size=page_size)
    if runs.page > runs.pages:  # página além do fim: mostra a última (achado 10)
        runs = reader.job_runs(job_name=job, status=status, page=runs.pages, page_size=page_size)

    def page_url(n: int) -> str:
        params = {"job": job or "", "status": status or "", "page": n, "page_size": page_size}
        return "/saude?" + urlencode({k: v for k, v in params.items() if v != ""})

    context = {
        "assets": build_asset_health(_universe(request), reader, now),
        "runs": runs,
        "job_names": reader.job_names(),
        "filters": {"job": job, "status": status},
        "status_labels": STATUS_LABELS,
        "pending_blocks": PENDING_BLOCKS,
        "page_url": page_url,
        "elapsed": lambda start: format_elapsed(start, now),
    }
    return render(request, "health.html", SECTIONS_BY_SLUG["saude"], context)


def _empty_screen_route(screen: EmptyScreen):  # type: ignore[no-untyped-def]
    def page(request: Request) -> Response:
        context = {"screen": screen}
        return render(request, "empty_screen.html", SECTIONS_BY_SLUG[screen.slug], context)

    return page


def register(app: FastAPI) -> set[str]:
    """Registra as telas implementadas e devolve os slugs de seção que elas cobrem."""
    html = {"methods": ["GET"], "response_class": HTMLResponse}
    app.add_api_route("/ativos", assets_page, **html)  # type: ignore[arg-type]
    app.add_api_route("/ativos/{asset_id}", asset_detail_page, **html)  # type: ignore[arg-type]
    app.add_api_route("/api/ativos/{asset_id}/candles", asset_candles_api, methods=["GET"])
    app.add_api_route("/saude", health_page, **html)  # type: ignore[arg-type]
    for screen in SCREENS_BY_SLUG.values():
        path = SECTIONS_BY_SLUG[screen.slug].path
        app.add_api_route(path, _empty_screen_route(screen), **html)  # type: ignore[arg-type]
    return {"ativos", "saude", *SCREENS_BY_SLUG}
