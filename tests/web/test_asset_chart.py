"""US-097: gráfico de candles D1 por ativo (página, dados e legenda)."""

import json
import time
from datetime import date, timedelta

from market_signals.marketdata.candles import DayBasis
from market_signals.universe import load_universe
from market_signals.web.app import WebConfig, create_app
from market_signals.web.read_model import NoDataReader
from tests.web.fixture_reader import FixtureReader, stored
from tests.web.helpers import local_client

UNIVERSE = load_universe()
LEGEND = (
    "Série bruta: sem ajuste de proventos e desdobramentos; eventos corporativos ainda não "
    "carregados."
)


def reader() -> FixtureReader:
    return FixtureReader(
        {
            # 05/11 ausente (sem candle): não pode ser interpolado.
            "petrobras_pn": [
                stored("petrobras_pn", date(2026, 11, 3), "50.71"),
                stored("petrobras_pn", date(2026, 11, 4), "47.12", approximate=False),
                stored("petrobras_pn", date(2026, 11, 6), "48.00"),
            ],
            "bitcoin_usdt_provisional": [
                stored(
                    "bitcoin_usdt_provisional", date(2026, 12, 9), "50433.05000000",
                    source_id="binance_spot_public", day_basis=DayBasis.UTC_DAY,
                )
            ],
        }
    )  # fmt: skip


def client(r: FixtureReader | NoDataReader | None = None):  # type: ignore[no-untyped-def]
    return local_client(create_app(WebConfig(), r or reader(), UNIVERSE))


def test_api_returns_stored_values_as_text_without_gap_filling() -> None:
    data = client().get("/api/ativos/petrobras_pn/candles").json()
    assert [c["time"] for c in data["candles"]] == ["2026-11-03", "2026-11-04", "2026-11-06"]
    nov4 = data["candles"][1]
    assert nov4["close"] == "47.12" and isinstance(nov4["close"], str)
    assert nov4["tip"]["close"] == "47,12"
    assert nov4["tip"]["source"] == "B3 — Séries Históricas (COTAHIST)"
    assert nov4["tip"]["approximate"] is False
    assert data["candles"][0]["tip"]["approximate"] is True
    assert data["utc_axis"] is False and data["provisional"] is True


def test_page_has_chart_period_buttons_legend_and_no_signals() -> None:
    html = client().get("/ativos/petrobras_pn").text
    for code in ("1M", "6M", "1A", "tudo"):
        assert f">{code}</button>" in html
    assert LEGEND in html
    assert "Origem: B3 — Séries Históricas (COTAHIST)" in html
    assert "Sinais: nenhum sinal registrado." in html
    assert "lightweight-charts.standalone.production.js" in html
    embedded = html[html.index('id="grafico-dados">') + 19 :]
    payload = json.loads(embedded[: embedded.index("</script>")])
    assert len(payload["candles"]) == 3


def test_crypto_chart_shows_utc_axis_and_provisional_label() -> None:
    html = client().get("/ativos/bitcoin_usdt_provisional").text
    assert "eixo de datas em UTC" in html
    assert "provisória" in html
    assert "fonte provisória — exchange de referência ainda não definida (Q-17)" in html
    data = client().get("/api/ativos/bitcoin_usdt_provisional/candles").json()
    assert data["utc_axis"] is True and data["day_basis"] == "utc_day"
    assert data["candles"][0]["tip"]["date"] == "09/12/2026 (dia UTC)"
    assert data["candles"][0]["tip"]["available_at"].endswith("UTC")


def test_asset_without_candles_shows_honest_empty_state() -> None:
    html = client(NoDataReader()).get("/ativos/weg_on").text
    assert "Sem dados coletados para WEGE3" in html
    assert 'id="grafico-dados"' not in html
    assert "Sinais: nenhum sinal registrado." in html


def test_unknown_asset_is_404() -> None:
    assert client().get("/ativos/nao_existe").status_code == 404
    assert client().get("/api/ativos/nao_existe/candles").status_code == 404


def test_chart_js_uses_attribution_and_does_not_compute_prices() -> None:
    from market_signals.web.app import WEB_DIR

    js = (WEB_DIR / "static" / "js" / "chart.js").read_text(encoding="utf-8")
    assert "attributionLogo: true" in js
    assert "Math.random" not in js


def test_ten_years_of_candles_load_fast() -> None:
    start = date(2016, 1, 1)
    many = [stored("petrobras_pn", start + timedelta(days=i), "30.00") for i in range(3650)]
    c = client(FixtureReader({"petrobras_pn": many}))
    began = time.perf_counter()
    response = c.get("/ativos/petrobras_pn")
    assert response.status_code == 200
    assert time.perf_counter() - began < 3.0
