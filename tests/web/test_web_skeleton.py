"""US-092: esqueleto da interface (leiaute, navegação, faixas, componentes, escuta local)."""

import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from market_signals.web.app import WebConfig, build_templates, create_app
from market_signals.web.read_model import DataUpdate, NoDataReader
from market_signals.web.sections import SECTIONS
from market_signals.web.texts import NETWORK_BANNER, NO_DATA_YET, PRELIMINARY_LABEL, RISK_WARNING
from tests.conftest import read_log_records
from tests.web.helpers import digits_in_main, local_client

RF035_ORDER = [
    "Sinais atuais",
    "Histórico de sinais",
    "Ativos (gráfico)",
    "Universo cripto",
    "Desempenho real",
    "Carteira simulada",
    "Calibração",
    "Backtests",
    "Modelos",
    "Saúde dos dados e operação",
    "Alertas",
    "Prontidão comercial",
    "Diário",
]
EXTRA_PAGES = ["/interno/componentes", "/sobre"]


@pytest.fixture
def client() -> TestClient:
    return local_client(create_app(WebConfig(), NoDataReader()))


def all_paths() -> list[str]:
    return [s.path for s in SECTIONS] + EXTRA_PAGES


def test_menu_has_every_rf035_section_in_order(client: TestClient) -> None:
    assert [s.title for s in SECTIONS] == RF035_ORDER
    html = client.get("/sobre").text
    positions = [html.find(title) for title in RF035_ORDER]
    assert all(p > 0 for p in positions)
    assert positions == sorted(positions)


@pytest.mark.parametrize("path", all_paths())
def test_every_page_shows_preliminary_risk_and_last_update(client: TestClient, path: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    html = response.text
    assert PRELIMINARY_LABEL in html
    assert RISK_WARNING in html
    assert NO_DATA_YET in html
    assert NETWORK_BANNER not in html
    assert 'lang="pt-BR"' in html


@pytest.mark.parametrize("path", all_paths())
def test_empty_database_shows_no_numbers_in_any_page(client: TestClient, path: str) -> None:
    """Regra da fatia: banco vazio => nenhum número de preço, métrica ou sinal na tela."""
    assert digits_in_main(client.get(path).text) == []


@pytest.mark.parametrize("section", SECTIONS, ids=lambda s: s.slug)
def test_section_without_screen_says_which_story_delivers_it(
    client: TestClient, section: object
) -> None:
    from market_signals.web.sections import Section

    assert isinstance(section, Section)
    html = client.get(section.path).text
    if 'data-testid="under-construction"' in html:
        assert all(story in html for story in section.stories)


def test_home_redirects_to_assets(client: TestClient) -> None:
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "/ativos"


def test_last_update_indicator_shows_collection_time_in_brasilia() -> None:
    from datetime import UTC, datetime

    class Reader:
        def last_data_update(self) -> DataUpdate | None:
            return DataUpdate(datetime(2026, 12, 10, 0, 30, tzinfo=UTC), ("Fonte X",))

    html = local_client(create_app(WebConfig(), Reader())).get("/sobre").text
    assert "09/12/2026 21:30 (Brasília)" in html
    assert "Fonte X" in html
    assert NO_DATA_YET not in html


# --- Escuta local (RN-036) ---


def test_default_config_is_loopback_only() -> None:
    assert WebConfig().host == "127.0.0.1"
    assert not WebConfig().exposed
    assert not WebConfig(host="::1").exposed


def test_non_loopback_client_is_refused_when_not_exposed() -> None:
    app = create_app(WebConfig(), NoDataReader())
    remote = TestClient(app, base_url="http://127.0.0.1:8000", client=("192.168.0.20", 50000))
    assert remote.get("/sobre").status_code == 403


def test_ipv6_loopback_client_is_accepted() -> None:
    app = create_app(WebConfig(), NoDataReader())
    client = TestClient(app, base_url="http://[::1]:8000", client=("::1", 50000))
    assert client.get("/sobre").status_code == 200


def test_unknown_host_header_is_refused_when_not_exposed() -> None:
    """Proteção contra DNS rebinding: Host diferente de localhost/127.0.0.1/[::1]."""
    app = create_app(WebConfig(), NoDataReader())
    client = TestClient(app, base_url="http://evil.example:8000", client=("127.0.0.1", 50000))
    assert client.get("/sobre").status_code == 400


def test_exposed_config_logs_warning_and_shows_banner_everywhere(tmp_path: Path) -> None:
    from market_signals.logging_setup import configure_logging

    configure_logging(tmp_path)
    config = WebConfig(host="0.0.0.0", allowed_hosts=("192.168.0.10",))  # noqa: S104 - teste
    app = create_app(config, NoDataReader())
    records = read_log_records(tmp_path)
    assert any(r["event"] == "web_exposed_on_network" and r["level"] == "warning" for r in records)
    client = TestClient(app, base_url="http://192.168.0.10:8000", client=("192.168.0.20", 1))
    for path in all_paths():
        html = client.get(path).text
        assert NETWORK_BANNER in html, path
    # Achado 15 (M1A): Host continua validado no modo exposto (DNS rebinding).
    rebinding = TestClient(app, base_url="http://attacker.example:8000", client=("192.168.0.20", 1))
    assert rebinding.get("/ativos").status_code == 400
    logging.getLogger().handlers.clear()


def test_security_headers_on_every_response(client: TestClient) -> None:
    for path in ("/ativos", "/static/css/app.css", "/nao-existe"):
        headers = client.get(path).headers
        assert headers["X-Frame-Options"] == "DENY"
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert "default-src 'self'" in headers["Content-Security-Policy"]
        assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]


# --- Componentes ---


def test_components_guide_shows_standard_components(client: TestClient) -> None:
    html = client.get("/interno/componentes").text
    for marker in [
        "data-sortable",
        "data-filter-table",
        "metric-card",
        "SIMULADO",
        "REAL",
        "SOMBRA",
        "PRELIMINAR",
        "badge-origin",
        "não validado",
        "provisória",
        'data-testid="empty-state"',
        "error-state",
        "banner-danger",
    ]:
        assert marker in html, marker


def _render_card(call: str) -> str:
    env = build_templates().env
    template = env.from_string('{% import "components.html" as ui %}' + call)
    return template.render()


@pytest.mark.parametrize(
    ("call", "missing"),
    [
        ('{{ ui.metric_card("Acurácia", "VALOR_SECRETO") }}', "natureza"),
        (
            '{{ ui.metric_card("Acurácia", "VALOR_SECRETO", nature="REAL", n=10, '
            'computed_at="x") }}',
            "período",
        ),
        (
            '{{ ui.metric_card("Acurácia", "VALOR_SECRETO", nature="REAL", period="p", '
            'computed_at="x") }}',
            "n",
        ),
        (
            '{{ ui.metric_card("Acurácia", "VALOR_SECRETO", nature="REAL", period="p", n=10) }}',
            "calculado em",
        ),
    ],
)
def test_metric_card_without_context_does_not_render_value(call: str, missing: str) -> None:
    html = _render_card(call)
    assert "VALOR_SECRETO" not in html
    assert "Erro de uso do cartão de métrica" in html
    assert missing in html


def test_metric_card_with_full_context_renders_value() -> None:
    from datetime import UTC, datetime

    env = build_templates().env
    html = env.from_string(
        '{% import "components.html" as ui %}'
        '{{ ui.metric_card("Acurácia", "VALOR", nature="REAL", period="último mês", n=30, '
        "computed_at=when) }}"
    ).render(when=datetime(2026, 12, 10, 12, 0, tzinfo=UTC))
    assert "VALOR" in html
    assert "n = 30" in html
    assert "10/12/2026 09:00 (Brasília)" in html
    assert "Erro de uso" not in html


def test_change_macro_uses_icon_and_text_not_only_color() -> None:
    from decimal import Decimal

    env = build_templates().env
    tpl = env.from_string('{% import "components.html" as ui %}{{ ui.change(v) }}')
    up = tpl.render(v=Decimal("1.5"))
    down = tpl.render(v=Decimal("-0.25"))
    assert "▲" in up and "alta" in up and "+1,50%" in up
    assert "▼" in down and "queda" in down and "-0,25%" in down


def test_chart_library_license_and_notice_are_served(client: TestClient) -> None:
    lic = client.get("/static/vendor/lightweight-charts/LICENSE")
    notice = client.get("/static/vendor/lightweight-charts/NOTICE")
    assert lic.status_code == 200 and "Apache License" in lic.text
    assert notice.status_code == 200 and "https://www.tradingview.com/" in notice.text
    assert "https://www.tradingview.com/" in client.get("/sobre").text


def test_build_app_from_settings_uses_configured_host() -> None:
    from market_signals.config import Settings
    from market_signals.web.server import build_app

    app = build_app(Settings(web_host="127.0.0.1", web_port=8123))
    assert app.state.config == WebConfig(host="127.0.0.1", port=8123)


def test_about_page_lists_catalog_sources_with_terms() -> None:
    from market_signals.universe import load_universe

    universe = load_universe()
    html = local_client(create_app(WebConfig(), NoDataReader(), universe)).get("/sobre").text
    for source in universe.sources.values():
        assert source.name in html
        assert source.terms_url in html
    assert "provisória" in html
