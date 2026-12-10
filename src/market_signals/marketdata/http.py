"""Cliente HTTP das fontes de dados: novas tentativas com recuo, intervalo mínimo entre
requisições e cache local das respostas brutas (RNF-016).

- 404 = "não publicado" (ex.: arquivo do dia ainda não saiu ou dia sem pregão): sem nova tentativa.
- 429, 418, 5xx e erros de rede: novas tentativas com recuo exponencial, respeitando
  `Retry-After` quando presente.
- Respostas brutas ficam em `var/cache/raw/<fonte>/` com um `.meta.json` (URL e instante da
  coleta em UTC). Com cache, o instante da coleta é o da gravação original, não o da leitura.
"""

import hashlib
import json
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import httpx

from market_signals import __version__
from market_signals.redaction import redact
from market_signals.timeutils import ensure_utc, to_iso_utc, utc_now

USER_AGENT = f"market-signals/{__version__} (uso interno)"
RETRY_STATUSES = frozenset({418, 429, 500, 502, 503, 504})
MAX_RETRY_AFTER_SECONDS = 120.0


class FetchError(RuntimeError):
    """A fonte falhou depois de esgotadas as tentativas (mensagem já redigida)."""


class NotPublishedError(FetchError):
    """A fonte respondeu 404: recurso ainda não publicado ou inexistente."""


class InvalidContentError(FetchError):
    """A fonte respondeu 200, mas o conteúdo não passou na validação (não vai para o cache)."""


Validator = Callable[[bytes], None]


@dataclass(frozen=True)
class RawResponse:
    url: str
    content: bytes
    fetched_at: datetime
    from_cache: bool


class HttpFetcher:
    def __init__(
        self,
        client: httpx.Client,
        cache_dir: Path | None,
        *,
        retries: int = 3,
        backoff_seconds: float = 1.0,
        min_interval_seconds: float = 1.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], datetime] = utc_now,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._client = client
        self._cache_dir = cache_dir
        self._retries = retries
        self._backoff = backoff_seconds
        self._min_interval = min_interval_seconds
        self._sleep = sleep
        self._clock = clock
        self._monotonic = monotonic
        self._last_request: float | None = None
        self.requests_made = 0

    def get(
        self,
        url: str,
        *,
        params: Mapping[str, str | int] | None = None,
        cache_key: str | None = None,
        use_cache: bool = True,
        validate: Validator | None = None,
    ) -> RawResponse:
        """Busca `url`. Com `cache_key` e `use_cache`, devolve o bruto já salvo, se houver e for
        válido; com `cache_key`, salva o bruto obtido **só depois** de passar em `validate`
        (achado 2 do parecer M1A: página de erro com status 200 nunca fica no cache)."""
        if cache_key and use_cache:
            cached = self._read_cache(cache_key)
            if cached is not None and _is_valid(cached.content, validate):
                return cached
        content = self._fetch_with_retries(url, params)
        fetched_at = ensure_utc(self._clock())
        if validate is not None:
            try:
                validate(content)
            except ValueError as exc:
                raise InvalidContentError(redact(f"Conteúdo inválido em {url}: {exc}")) from exc
        if cache_key:
            self._write_cache(cache_key, url, content, fetched_at)
        return RawResponse(url, content, fetched_at, from_cache=False)

    def _throttle(self) -> None:
        if self._last_request is not None:
            wait = self._min_interval - (self._monotonic() - self._last_request)
            if wait > 0:
                self._sleep(wait)
        self._last_request = self._monotonic()

    def _fetch_with_retries(self, url: str, params: Mapping[str, str | int] | None) -> bytes:
        last_problem = "sem resposta"
        retry_after: float | None = None
        for attempt in range(self._retries + 1):
            if attempt > 0:
                backoff = self._backoff * (2 ** (attempt - 1))
                self._sleep(retry_after if retry_after is not None else backoff)
            retry_after = None
            self._throttle()
            self.requests_made += 1
            try:
                response = self._client.get(url, params=params)
            except httpx.HTTPError as exc:
                last_problem = f"{type(exc).__name__}: {exc}"
                continue
            if response.status_code == 200:
                return response.content
            if response.status_code == 404:
                raise NotPublishedError(redact(f"404 em {url}"))
            last_problem = f"HTTP {response.status_code}"
            if response.status_code not in RETRY_STATUSES:
                break
            retry_after = _retry_after_seconds(response)
        raise FetchError(
            redact(f"Falha ao obter {url} após {attempt + 1} tentativa(s): {last_problem}")
        )

    def _cache_paths(self, cache_key: str) -> tuple[Path, Path]:
        assert self._cache_dir is not None
        safe = Path(cache_key)
        if safe.is_absolute() or ".." in safe.parts:
            raise ValueError(f"Chave de cache inválida: {cache_key}")
        path = self._cache_dir / safe
        return path, path.with_name(path.name + ".meta.json")

    def _read_cache(self, cache_key: str) -> RawResponse | None:
        if self._cache_dir is None:
            return None
        path, meta_path = self._cache_paths(cache_key)
        if not (path.is_file() and meta_path.is_file()):
            return None
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != meta.get("sha256"):
            return None  # cache corrompido: baixa de novo
        return RawResponse(
            meta["url"], content, ensure_utc(datetime.fromisoformat(meta["fetched_at"])), True
        )

    def _write_cache(self, cache_key: str, url: str, content: bytes, fetched_at: datetime) -> None:
        if self._cache_dir is None:
            return
        path, meta_path = self._cache_paths(cache_key)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_bytes(content)
        tmp.replace(path)
        meta = {
            "url": redact(url),
            "fetched_at": to_iso_utc(fetched_at),
            "sha256": hashlib.sha256(content).hexdigest(),
            "bytes": len(content),
        }
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")


def _is_valid(content: bytes, validate: Validator | None) -> bool:
    if validate is None:
        return True
    try:
        validate(content)
    except ValueError:
        return False  # cache inválido (ex.: gravado antes desta validação): baixa de novo
    return True


def _retry_after_seconds(response: httpx.Response) -> float | None:
    value = response.headers.get("Retry-After")
    if value is None:
        return None
    try:
        return min(max(float(value), 0.0), MAX_RETRY_AFTER_SECONDS)
    except ValueError:
        return None


def build_client(timeout_seconds: float = 60.0) -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT},
        timeout=timeout_seconds,
        follow_redirects=True,
    )
