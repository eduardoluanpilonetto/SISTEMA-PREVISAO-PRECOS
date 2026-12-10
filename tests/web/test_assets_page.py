"""US-096: tela Ativos — último preço, variação bruta calculada no servidor e origem do dado."""

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from market_signals.marketdata.candles import DayBasis
from market_signals.universe import load_universe
from market_signals.web.app import WebConfig, create_app
from market_signals.web.asset_views import build_asset_rows, daily_change_percent
from market_signals.web.read_model import NoDataReader
from market_signals.web.texts import RAW_SERIES_LABEL
from tests.web.fixture_reader import FixtureReader, stored
from tests.web.helpers import digits_in_main, local_client

UNIVERSE = load_universe()


def fixture_reader() -> FixtureReader:
    return FixtureReader(
        {
            "petrobras_pn": [
                stored("petrobras_pn", date(2026, 11, 3), "50.71"),
                stored("petrobras_pn", date(2026, 11, 4), "47.12"),
            ],
            "vale_on": [stored("vale_on", date(2026, 11, 4), "62.35")],
            "bitcoin_usdt_provisional": [
                stored(
                    "bitcoin_usdt_provisional", date(2026, 12, 8), "47328.08000000",
                    source_id="binance_spot_public", day_basis=DayBasis.UTC_DAY,
                ),
                stored(
                    "bitcoin_usdt_provisional", date(2026, 12, 9), "50433.05000000",
                    source_id="binance_spot_public", day_basis=DayBasis.UTC_DAY,
                    collected=datetime(2026, 12, 10, 0, 40, tzinfo=UTC),
                ),
            ],
        }
    )  # fmt: skip


@pytest.mark.parametrize(
    ("last", "previous", "expected"),
    [
        # Calculados à mão: (47,12 - 50,71) / 50,71 = -7,0794715...%
        ("47.12", "50.71", "-7.08"),
        # (50433,05 - 47328,08) / 47328,08 = +6,5605...%
        ("50433.05000000", "47328.08000000", "6.56"),
        ("10", "10", "0.00"),
    ],
)
def test_daily_change_matches_hand_calculation(last: str, previous: str, expected: str) -> None:
    value = daily_change_percent(Decimal(last), Decimal(previous))
    assert value is not None
    assert value.quantize(Decimal("0.01")) == Decimal(expected)


def test_daily_change_without_valid_previous_is_none() -> None:
    assert daily_change_percent(Decimal("1"), Decimal("0")) is None


def test_one_row_per_asset_equities_then_crypto_group() -> None:
    rows = build_asset_rows(UNIVERSE, fixture_reader())
    assert len(rows) == 17
    assert [r.asset.asset_class.value for r in rows] == ["equity"] * 15 + ["crypto"] * 2
    petr = rows[0]
    assert petr.symbol == "PETR4"
    assert petr.last is not None and petr.last.close == Decimal("47.12")
    assert petr.change_pct is not None and round(petr.change_pct, 2) == Decimal("-7.08")
    assert petr.validation == "not_validated"
    vale = rows[1]
    assert vale.change_pct is None  # só um candle: sem variação
    btc = rows[15]
    assert btc.validation == "provisional"


def test_page_renders_prices_change_origin_and_badges() -> None:
    html = local_client(create_app(WebConfig(), fixture_reader(), UNIVERSE)).get("/ativos").text
    assert html.count('data-testid="asset-row"') == 17
    assert "Ações B3 — universo do MVP" in html
    assert "Cripto — fonte provisória (só visualização)" in html
    assert RAW_SERIES_LABEL in html
    assert "47,12" in html
    assert "▼" in html and "-7,08%" in html and "queda" in html
    assert "▲" in html and "+6,56%" in html
    assert "04/11/2026" in html
    assert "B3 — Séries Históricas (COTAHIST)" in html
    assert "10/12/2026 16:00 (Brasília)" in html
    # Cripto: Brasília e UTC, selo provisória e rótulo da Q-17.
    assert "09/12/2026 21:40 (Brasília) · 10/12/2026 00:40 UTC" in html
    assert "fonte provisória — exchange de referência ainda não definida (Q-17)" in html
    assert "não validado" in html and "provisória" in html
    assert 'href="/ativos/petrobras_pn"' in html
    assert 'data-filter-attr="classe"' in html and "data-sortable" in html


def test_asset_without_candle_says_no_data_never_zero() -> None:
    html = local_client(create_app(WebConfig(), fixture_reader(), UNIVERSE)).get("/ativos").text
    weg_row = html[html.index('href="/ativos/weg_on"') :]
    weg_row = weg_row[: weg_row.index("</tr>")]
    assert "sem dados coletados" in weg_row
    assert "0,00" not in weg_row


def test_empty_database_lists_assets_without_any_number() -> None:
    html = local_client(create_app(WebConfig(), NoDataReader(), UNIVERSE)).get("/ativos").text
    assert html.count("sem dados coletados") == 17
    assert digits_in_main(html) == []


def test_list_is_not_editable() -> None:
    html = local_client(create_app(WebConfig(), fixture_reader(), UNIVERSE)).get("/ativos").text
    assert "<form" not in html and 'method="post"' not in html.lower()
    app = create_app(WebConfig(), fixture_reader(), UNIVERSE)
    assert local_client(app).post("/ativos").status_code == 405
