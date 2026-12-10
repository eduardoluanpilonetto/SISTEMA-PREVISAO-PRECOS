"""US-098: saúde dos dados por ativo e histórico de execuções de jobs."""

from datetime import UTC, date, datetime, timedelta

from market_signals.universe import load_universe
from market_signals.web.app import WebConfig, create_app
from market_signals.web.health_views import build_asset_health
from market_signals.web.read_model import NoDataReader
from tests.web.fixture_reader import FixtureReader, run_view, stored
from tests.web.helpers import local_client

UNIVERSE = load_universe()
NOW = datetime(2026, 12, 10, 18, 0, tzinfo=UTC)  # 15:00 em Brasília


def reader() -> FixtureReader:
    equities = run_view(
        "marketdata.equities_d1", "failed", NOW - timedelta(hours=1),
        finished=NOW - timedelta(minutes=59),
        error="vale_on: arquivo indisponível",
        details={"assets": {
            "petrobras_pn": {"status": "ok"},
            "vale_on": {"status": "failed", "error": "COTAHIST_D09122026: HTTP 503"},
        }},
        items=15,
    )  # fmt: skip
    old_fail = run_view(
        "marketdata.crypto_d1_provisional", "failed", NOW - timedelta(days=2),
        finished=NOW - timedelta(days=2), error="HTTP 503",
        details={"assets": {"bitcoin_usdt_provisional": {"status": "failed", "error": "HTTP 503"}}},
    )  # fmt: skip
    running = run_view("ops.noop", "running", NOW - timedelta(minutes=5))
    return FixtureReader(
        {"petrobras_pn": [stored("petrobras_pn", date(2026, 12, 9), "41.18")]},
        [equities, old_fail, running],
    )


def test_last_attempt_per_asset_and_failure_today() -> None:
    rows = {h.asset.id: h for h in build_asset_health(UNIVERSE, reader(), NOW)}
    assert rows["petrobras_pn"].attempt.status == "ok"
    assert rows["petrobras_pn"].last is not None
    vale = rows["vale_on"].attempt
    assert vale.status == "failed" and vale.failed_today
    assert vale.error == "COTAHIST_D09122026: HTTP 503"
    btc = rows["bitcoin_usdt_provisional"].attempt
    assert btc.status == "failed" and not btc.failed_today
    assert (
        rows["ether_usdt_provisional"].attempt.status == "failed"
    )  # sem entrada: falha da execução


def test_page_shows_red_failure_with_message_and_time(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import market_signals.web.pages as pages

    monkeypatch.setattr(pages, "utc_now", lambda: NOW)
    html = local_client(create_app(WebConfig(), reader(), UNIVERSE)).get("/saude").text
    vale = html[html.rindex("<tr", 0, html.index('href="/ativos/vale_on"')) :]
    vale = vale[: vale.index("</tr>")]
    assert 'class="row-fail"' in vale and "✖" in vale
    assert "COTAHIST_D09122026: HTTP 503" in vale
    assert "10/12/2026 14:01 (Brasília)" in vale
    assert "sem dados coletados" in html
    tables = html[html.index('id="tabela-saude"') : html.index('id="h-pendentes"')]
    assert "atrasad" not in tables.lower()  # status "atrasado" não existe nesta versão


def test_runs_table_running_elapsed_filters_and_pagination(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    import market_signals.web.pages as pages

    monkeypatch.setattr(pages, "utc_now", lambda: NOW)
    client = local_client(create_app(WebConfig(), reader(), UNIVERSE))
    html = client.get("/saude").text
    assert html.count('data-testid="run-row"') == 3
    assert "em andamento há 5 min" in html
    assert "abandonad" not in html.lower()
    assert "PartialFailure: vale_on: arquivo indisponível" in html
    only = client.get("/saude?status=failed&job=marketdata.equities_d1").text
    assert only.count('data-testid="run-row"') == 1
    paged = client.get("/saude?page=2&page_size=2").text
    assert paged.count('data-testid="run-row"') == 1
    assert "página 2 de 2" in paged
    assert client.get("/saude?page=0").status_code == 422


def test_empty_database_and_pending_blocks_name_stories() -> None:
    html = local_client(create_app(WebConfig(), NoDataReader(), UNIVERSE)).get("/saude").text
    assert "Nenhuma execução registrada" in html
    assert html.count("nenhuma tentativa registrada") == 17
    for story in ("US-010", "US-012", "US-014", "US-013", "US-044", "US-038", "US-053"):
        assert story in html
    assert "Em construção" not in html


def test_page_beyond_the_end_shows_last_page_and_huge_page_is_rejected() -> None:
    """Achado 10 (M1A): página grande não gera erro 500."""
    client = local_client(create_app(WebConfig(), reader(), UNIVERSE))
    beyond = client.get("/saude?page=50&page_size=2")
    assert beyond.status_code == 200 and "página 2 de 2" in beyond.text
    assert client.get("/saude?page=99999999999999999999").status_code == 422
