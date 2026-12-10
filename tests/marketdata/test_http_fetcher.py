"""Cliente HTTP das fontes: novas tentativas, recuo, Retry-After, 404 e cache bruto (RNF-016)."""

from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from market_signals.marketdata.http import FetchError, HttpFetcher, NotPublishedError

NOW = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def make(handler, tmp_path: Path | None = None, retries: int = 3):  # type: ignore[no-untyped-def]
    sleeps: list[float] = []
    client = httpx.Client(transport=httpx.MockTransport(handler))
    fetcher = HttpFetcher(
        client, tmp_path, retries=retries, sleep=sleeps.append, clock=lambda: NOW,
        min_interval_seconds=0,
    )  # fmt: skip
    return fetcher, sleeps


def test_success_and_cache_round_trip(tmp_path: Path) -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url)
        return httpx.Response(200, content=b"dados")

    fetcher, _ = make(handler, tmp_path)
    first = fetcher.get("https://x.test/a.zip", cache_key="a.zip")
    second = fetcher.get("https://x.test/a.zip", cache_key="a.zip")
    assert first.content == second.content == b"dados"
    assert not first.from_cache and second.from_cache
    assert second.fetched_at == NOW
    assert len(calls) == 1
    refreshed = fetcher.get("https://x.test/a.zip", cache_key="a.zip", use_cache=False)
    assert not refreshed.from_cache and len(calls) == 2


def test_corrupted_cache_is_downloaded_again(tmp_path: Path) -> None:
    fetcher, _ = make(lambda r: httpx.Response(200, content=b"ok"), tmp_path)
    fetcher.get("https://x.test/a", cache_key="a")
    (tmp_path / "a").write_bytes(b"corrompido")
    assert fetcher.get("https://x.test/a", cache_key="a").from_cache is False


def test_404_is_not_published_without_retry() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(404)

    fetcher, sleeps = make(handler)
    with pytest.raises(NotPublishedError):
        fetcher.get("https://x.test/D10122026.ZIP")
    assert len(calls) == 1 and sleeps == []


def test_server_errors_retry_with_exponential_backoff_then_fail() -> None:
    fetcher, sleeps = make(lambda r: httpx.Response(503))
    with pytest.raises(FetchError, match="4 tentativa"):
        fetcher.get("https://x.test/a?apikey=SEGREDO99")
    assert sleeps == [1.0, 2.0, 4.0]
    assert fetcher.requests_made == 4


def test_error_message_is_redacted() -> None:
    fetcher, _ = make(lambda r: httpx.Response(500), retries=0)
    with pytest.raises(FetchError) as info:
        fetcher.get("https://x.test/a?apikey=SEGREDO99")
    assert "SEGREDO99" not in str(info.value)


def test_retry_after_is_respected_and_recovery_works() -> None:
    responses = iter([httpx.Response(429, headers={"Retry-After": "7"}), httpx.Response(200)])
    fetcher, sleeps = make(lambda r: next(responses))
    assert fetcher.get("https://x.test/a").content == b""
    assert sleeps == [7.0]


def test_network_errors_are_retried() -> None:
    attempts = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise httpx.ConnectError("sem rede")
        return httpx.Response(200, content=b"ok")

    fetcher, sleeps = make(handler)
    assert fetcher.get("https://x.test/a").content == b"ok"
    assert sleeps == [1.0, 2.0]


def test_client_error_is_not_retried() -> None:
    fetcher, sleeps = make(lambda r: httpx.Response(400))
    with pytest.raises(FetchError, match="HTTP 400"):
        fetcher.get("https://x.test/a")
    assert sleeps == []


def test_min_interval_between_requests() -> None:
    sleeps: list[float] = []
    ticks = iter([0.0, 0.2, 0.2])
    fetcher = HttpFetcher(
        httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200))),
        None, sleep=sleeps.append, monotonic=lambda: next(ticks), min_interval_seconds=1.0,
    )  # fmt: skip
    fetcher.get("https://x.test/1")
    fetcher.get("https://x.test/2")
    assert sleeps == [pytest.approx(0.8)]


def test_cache_key_cannot_escape_cache_dir(tmp_path: Path) -> None:
    fetcher, _ = make(lambda r: httpx.Response(200), tmp_path)
    with pytest.raises(ValueError, match="inválida"):
        fetcher.get("https://x.test/a", cache_key="../fora")


def test_invalid_content_is_not_cached_and_invalid_cache_is_refetched(tmp_path: Path) -> None:
    """Achado 2 (M1A): validar antes de gravar no cache; cache inválido é baixado de novo."""
    from market_signals.marketdata.b3_cotahist import validate_zip
    from market_signals.marketdata.http import InvalidContentError
    from tests.marketdata.fixtures import cotahist_zip

    bodies = [b"<html>erro</html>", cotahist_zip([])]
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(200, content=bodies[min(len(calls) - 1, 1)])

    fetcher = HttpFetcher(
        httpx.Client(transport=httpx.MockTransport(handler)), tmp_path,
        sleep=lambda s: None, min_interval_seconds=0,
    )  # fmt: skip
    with pytest.raises(InvalidContentError, match="não é um ZIP válido"):
        fetcher.get("https://x/a.zip", cache_key="a.zip", validate=validate_zip)
    assert not (tmp_path / "a.zip").exists()
    good = fetcher.get("https://x/a.zip", cache_key="a.zip", validate=validate_zip)
    assert not good.from_cache
    assert fetcher.get("https://x/a.zip", cache_key="a.zip", validate=validate_zip).from_cache

    # Cache antigo gravado sem validação (ex.: antes desta correção): baixa de novo.
    bodies[:] = [cotahist_zip([]), cotahist_zip([])]
    unvalidated = HttpFetcher(
        httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=b"x"))),
        tmp_path, sleep=lambda s: None, min_interval_seconds=0,
    )  # fmt: skip
    unvalidated.get("https://x/b.zip", cache_key="b.zip")
    calls.clear()
    again = fetcher.get("https://x/b.zip", cache_key="b.zip", validate=validate_zip)
    assert not again.from_cache and calls == [1]
