"""US-099: seções sem dados com leiaute de referência e estado vazio honesto."""

import pytest

from market_signals.universe import load_universe
from market_signals.web.app import WebConfig, create_app
from market_signals.web.empty_screens import SCREENS, SCREENS_BY_SLUG
from market_signals.web.read_model import NoDataReader
from market_signals.web.sections import SECTIONS, SECTIONS_BY_SLUG
from market_signals.web.texts import RISK_WARNING
from tests.web.helpers import digits_in_main, local_client, main_text

EXPECTED = {
    "sinais", "historico", "universo-cripto", "desempenho", "carteira", "calibracao",
    "backtests", "modelos", "alertas", "prontidao", "diario",
}  # fmt: skip
DATA_STORIES = {
    "sinais": "US-051", "historico": "US-055", "universo-cripto": "US-084",
    "desempenho": "US-057", "carteira": "US-058", "calibracao": "US-059",
    "backtests": "US-061", "modelos": "US-060", "alertas": "US-054",
    "prontidao": "US-066", "diario": "US-063",
}  # fmt: skip


def get(slug: str) -> str:
    app = create_app(WebConfig(), NoDataReader(), load_universe())
    return local_client(app).get(SECTIONS_BY_SLUG[slug].path).text


def test_the_eleven_sections_have_empty_screens_and_no_page_is_under_construction() -> None:
    assert set(SCREENS_BY_SLUG) == EXPECTED
    assert {s.slug for s in SECTIONS} == EXPECTED | {"ativos", "saude"}


@pytest.mark.parametrize("slug", sorted(EXPECTED))
def test_empty_state_explains_what_why_and_stories(slug: str) -> None:
    html = get(slug)
    text = main_text(html)
    assert 'data-testid="empty-state"' in html
    assert "under-construction" not in html
    screen = SCREENS_BY_SLUG[slug]
    assert screen.what in text and screen.why in text
    assert DATA_STORIES[slug] in text
    assert html.count('data-testid="layout-block"') == len(screen.blocks)


@pytest.mark.parametrize("slug", sorted(EXPECTED))
def test_no_numbers_no_example_data_and_no_drawn_axes(slug: str) -> None:
    html = get(slug)
    assert digits_in_main(html) == []
    lowered = main_text(html).lower()
    assert "exemplo" not in lowered.replace("nenhum número aqui é dado real ou de exemplo", "")
    assert "<canvas" not in html and "<svg" not in html
    assert "lightweight-charts" not in html


def test_signals_example_text_from_backlog() -> None:
    assert (
        "Nenhum modelo foi treinado nem avaliado ainda. Pelas regras atuais, sinais só são "
        "gerados por um modelo que passou no gate de aceitação (em sombra ou aprovado)."
    ) in main_text(get("sinais"))


@pytest.mark.parametrize("slug", ["sinais", "historico", "desempenho"])
def test_signals_and_performance_show_rn030_warning(slug: str) -> None:
    html = get(slug)
    main = html[html.index('id="conteudo"') : html.index("</main>")]
    assert 'data-testid="risk-warning"' in main and RISK_WARNING in main


def test_nature_labels_appear_in_block_headers() -> None:
    natures = {b.nature for s in SCREENS for b in s.blocks if b.nature}
    assert natures == {"SIMULADO", "REAL", "SOMBRA", "PRELIMINAR"}
    html = get("desempenho")
    for css in ("badge-real", "badge-simulado", "badge-sombra", "badge-preliminar"):
        assert css in html[html.index('id="conteudo"') :]
