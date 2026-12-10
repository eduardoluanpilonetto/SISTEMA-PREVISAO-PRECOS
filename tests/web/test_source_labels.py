"""Achados 3 e 12 (M1A): rótulo Q-17 da fonte cripto em todas as telas; B3 sem texto de Q-17."""

from datetime import date

import pytest

from market_signals.marketdata.candles import DayBasis
from market_signals.universe import load_universe
from market_signals.web.app import WebConfig, create_app
from market_signals.web.server import source_display_names
from tests.web.fixture_reader import FixtureReader, run_view, stored
from tests.web.helpers import local_client

UNIVERSE = load_universe()
COLLECTED = stored("x", date(2026, 12, 9), "1").collected_at
Q17 = "fonte provisória — exchange de referência ainda não definida (Q-17)"


def client():  # type: ignore[no-untyped-def]
    reader = FixtureReader(
        {
            "petrobras_pn": [stored("petrobras_pn", date(2026, 12, 9), "41.18")],
            "bitcoin_usdt_provisional": [
                stored(
                    "bitcoin_usdt_provisional", date(2026, 12, 9), "50433.05",
                    source_id="binance_spot_public", day_basis=DayBasis.UTC_DAY,
                )
            ],
        },
        [run_view("marketdata.crypto_d1_provisional", "succeeded", COLLECTED)],
    )  # fmt: skip
    names = source_display_names(UNIVERSE)
    reader.source_names = (names["binance_spot_public"], names["b3_cotahist"])
    return local_client(create_app(WebConfig(), reader, UNIVERSE))


def test_display_name_carries_q17_only_for_crypto_source() -> None:
    names = source_display_names(UNIVERSE)
    assert names["binance_spot_public"].endswith(f"({Q17})")
    assert "Q-17" not in names["b3_cotahist"]


@pytest.mark.parametrize(
    "path", ["/ativos", "/ativos/bitcoin_usdt_provisional", "/saude", "/sobre"]
)
def test_q17_label_on_every_screen_with_crypto_source(path: str) -> None:
    html = client().get(path).text
    assert Q17 in html


def test_top_bar_shows_q17_label() -> None:
    html = client().get("/sinais").text
    bar = html[html.index('data-testid="last-update"') :]
    bar = bar[: bar.index("</header>")]
    assert Q17 in bar


def test_b3_provisional_badge_does_not_explain_q17() -> None:
    html = client().get("/sobre").text
    main = html[html.index("<main") :]
    b3_row = main[main.index("B3 — Séries Históricas (COTAHIST)") :]
    b3_row = b3_row[: b3_row.index("</tr>")]
    assert "provisória" in b3_row
    assert "Q-17" not in b3_row
