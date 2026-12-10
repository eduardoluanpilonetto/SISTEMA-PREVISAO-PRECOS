"""Catálogo de fontes e universo de ativos (RN-001, RN-007, RF-001; US-005).

Fonte da verdade: arquivos versionados `config/sources.toml` e `config/universe.toml`,
validados contra schema ao carregar (campos obrigatórios, ids únicos, fonte existente no
catálogo, vigência de tickers coerente). Configuração inválida interrompe a execução com
`ConfigurationError`.

- O identificador interno (`id`) é estável; o ticker é atributo com vigência (`valid_from`).
- Ativo removido (`removed_on`) sai do universo que recebe sinal; o histórico continua.
- Ativos de papel `visualization` (BTC/ETH provisórios) nunca entram em lista de sinais.
- O hash da configuração (`config_sha256`) é gravado em toda execução de job.
"""

import hashlib
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from market_signals.config import ConfigurationError
from market_signals.runtime import PROJECT_ROOT

CONFIG_DIR = PROJECT_ROOT / "config"
SOURCES_FILE = "sources.toml"
UNIVERSE_FILE = "universe.toml"

_ID = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{1,62}$")]
_TEXT = Annotated[str, Field(min_length=1)]


class UnknownSourceError(ConfigurationError):
    """Série sem fonte registrada no catálogo (RN-007): nenhum job pode usá-la."""


class UnknownAssetError(ConfigurationError):
    """Ativo não cadastrado no universo."""


class AssetClass(StrEnum):
    EQUITY = "equity"
    CRYPTO = "crypto"


class AssetRole(StrEnum):
    UNIVERSE = "universe"
    VISUALIZATION = "visualization"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Source(_Strict):
    id: _ID
    name: _TEXT
    data_kind: _TEXT
    endpoint: _TEXT
    terms_url: Annotated[str, Field(pattern=r"^https://")]
    terms_read_on: date
    restrictions: _TEXT
    series_type: Annotated[str, Field(pattern=r"^(raw|adjusted)$")]
    provisional: bool
    provisional_note: str | None = None
    # Quando verdadeiro, a nota provisória acompanha o nome da fonte em **todas** as telas
    # (critério da US-095 para a fonte cripto: rótulo Q-17 sempre visível).
    note_in_label: bool = False
    decided_in: _TEXT

    @model_validator(mode="after")
    def _note_when_provisional(self) -> Self:
        if self.provisional and not self.provisional_note:
            raise ValueError(f"fonte {self.id}: provisória exige provisional_note")
        if self.note_in_label and not self.provisional:
            raise ValueError(f"fonte {self.id}: note_in_label exige fonte provisória")
        return self

    @property
    def display_name(self) -> str:
        """Nome exibido nas telas (com a nota provisória quando `note_in_label`)."""
        if self.note_in_label and self.provisional_note:
            return f"{self.name} ({self.provisional_note})"
        return self.name


class Ticker(_Strict):
    symbol: Annotated[str, Field(pattern=r"^[A-Z0-9/]{2,20}$")]
    valid_from: date
    # Símbolo na API da fonte, quando difere do exibido (ex.: BTCUSDT para BTC/USDT).
    source_symbol: str | None = None


class Asset(_Strict):
    id: _ID
    name: _TEXT
    asset_class: AssetClass
    role: AssetRole
    market: _TEXT
    quote_currency: Annotated[str, Field(pattern=r"^[A-Z]{3,5}$")]
    primary_source: _ID
    secondary_source: _ID | None = None
    tickers: Annotated[tuple[Ticker, ...], Field(min_length=1)]
    removed_on: date | None = None

    @model_validator(mode="after")
    def _tickers_ordered(self) -> Self:
        starts = [t.valid_from for t in self.tickers]
        if starts != sorted(starts) or len(set(starts)) != len(starts):
            raise ValueError(f"ativo {self.id}: tickers devem ter valid_from crescente e único")
        if self.role is AssetRole.VISUALIZATION and self.asset_class is not AssetClass.CRYPTO:
            raise ValueError(f"ativo {self.id}: papel visualization só existe para cripto")
        return self

    def ticker_on(self, day: date) -> Ticker | None:
        """Ticker vigente na data (None antes do primeiro)."""
        current = None
        for ticker in self.tickers:
            if ticker.valid_from <= day:
                current = ticker
        return current

    @property
    def current_ticker(self) -> Ticker:
        return self.tickers[-1]

    def in_universe_on(self, day: date) -> bool:
        return self.role is AssetRole.UNIVERSE and (
            self.removed_on is None or day < self.removed_on
        )

    def ticker_periods(self) -> list[tuple[Ticker, date | None]]:
        """(ticker, último dia de vigência ou None) para cada ticker do ativo."""
        ends: list[date | None] = [
            date.fromordinal(nxt.valid_from.toordinal() - 1) for nxt in self.tickers[1:]
        ]
        ends.append(None)
        return list(zip(self.tickers, ends, strict=True))


class _SourcesFile(_Strict):
    version: _TEXT
    sources: Annotated[tuple[Source, ...], Field(min_length=1)]


class _UniverseFile(_Strict):
    version: _TEXT
    description: _TEXT
    assets: Annotated[tuple[Asset, ...], Field(min_length=1)]


@dataclass(frozen=True)
class Universe:
    version: str
    sources_version: str
    sources: dict[str, Source]
    assets: dict[str, Asset]
    config_sha256: str

    def source(self, source_id: str) -> Source:
        try:
            return self.sources[source_id]
        except KeyError:
            raise UnknownSourceError(
                f"Série sem fonte registrada no catálogo: '{source_id}'. Cadastre a fonte em "
                f"config/{SOURCES_FILE} (RN-007) antes de usá-la."
            ) from None

    def asset(self, asset_id: str) -> Asset:
        try:
            return self.assets[asset_id]
        except KeyError:
            raise UnknownAssetError(f"Ativo não cadastrado no universo: '{asset_id}'.") from None

    def active_equities(self, on: date) -> list[Asset]:
        """Ações do universo vigente na data (as que recebem sinal), na ordem do arquivo."""
        return [
            a
            for a in self.assets.values()
            if a.asset_class is AssetClass.EQUITY and a.in_universe_on(on)
        ]

    def signal_assets(self, on: date) -> list[Asset]:
        """Todos os ativos que podem receber sinal na data. Cripto top 100 entra no M5."""
        return self.active_equities(on)

    def visualization_assets(self) -> list[Asset]:
        return [a for a in self.assets.values() if a.role is AssetRole.VISUALIZATION]

    def displayable_assets(self) -> list[Asset]:
        """Ativos exibidos na interface: universo (inclusive removidos) e visualização."""
        return list(self.assets.values())

    def asset_for_symbol(self, symbol: str, on: date) -> Asset | None:
        for asset in self.assets.values():
            ticker = asset.ticker_on(on)
            if ticker is not None and ticker.symbol == symbol:
                return asset
        return None


def _read_toml(path: Path) -> dict[str, object]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ConfigurationError(f"Arquivo de configuração ausente: {path} ({exc})") from exc
    try:
        return tomllib.loads(raw.decode("utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        raise ConfigurationError(f"Arquivo de configuração malformado: {path}: {exc}") from exc


def _validation_message(path: Path, exc: ValidationError) -> str:
    details = "; ".join(
        f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in exc.errors()
    )
    return f"Configuração inválida em {path.name}: {details}"


def _duplicates(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    dup: list[str] = []
    for value in values:
        if value in seen:
            dup.append(value)
        seen.add(value)
    return dup


def _check_cross_references(sources: _SourcesFile, universe: _UniverseFile) -> None:
    if dup := _duplicates(s.id for s in sources.sources):
        raise ConfigurationError(f"Ids de fonte duplicados: {dup}")
    if dup := _duplicates(a.id for a in universe.assets):
        raise ConfigurationError(f"Ids de ativo duplicados: {dup}")
    known = {s.id for s in sources.sources}
    for asset in universe.assets:
        for ref in (asset.primary_source, asset.secondary_source):
            if ref is not None and ref not in known:
                raise UnknownSourceError(
                    f"Ativo {asset.id} usa fonte '{ref}' ausente do catálogo ({SOURCES_FILE})."
                )
    # Um mesmo símbolo não pode identificar dois ativos ao mesmo tempo.
    periods = [
        (t.symbol, t.valid_from, end, a.id)
        for a in universe.assets
        for t, end in a.ticker_periods()
    ]
    for i, (sym, start, end, owner) in enumerate(periods):
        for sym2, start2, end2, owner2 in periods[i + 1 :]:
            overlap = (end is None or start2 <= end) and (end2 is None or start <= end2)
            if sym == sym2 and owner != owner2 and overlap:
                raise ConfigurationError(
                    f"Ticker {sym} vigente ao mesmo tempo em {owner} e {owner2}."
                )


def load_universe(config_dir: Path = CONFIG_DIR) -> Universe:
    sources_path = config_dir / SOURCES_FILE
    universe_path = config_dir / UNIVERSE_FILE
    sources_data = _read_toml(sources_path)
    universe_data = _read_toml(universe_path)
    try:
        sources = _SourcesFile.model_validate(sources_data)
    except ValidationError as exc:
        raise ConfigurationError(_validation_message(sources_path, exc)) from exc
    try:
        universe = _UniverseFile.model_validate(universe_data)
    except ValidationError as exc:
        raise ConfigurationError(_validation_message(universe_path, exc)) from exc
    _check_cross_references(sources, universe)
    return Universe(
        version=universe.version,
        sources_version=sources.version,
        sources={s.id: s for s in sources.sources},
        assets={a.id: a for a in universe.assets},
        config_sha256=config_sha256(config_dir) or "",
    )


def config_sha256(config_dir: Path = CONFIG_DIR) -> str | None:
    """SHA-256 do catálogo + universo (conteúdo com fim de linha LF). None se faltar arquivo."""
    digest = hashlib.sha256()
    for name in (SOURCES_FILE, UNIVERSE_FILE):
        path = config_dir / name
        if not path.is_file():
            return None
        # Fim de linha normalizado: o mesmo conteúdo dá o mesmo hash no Windows e no Linux.
        content = path.read_bytes().replace(b"\r\n", b"\n")
        digest.update(name.encode() + b"\0" + content + b"\0")
    return digest.hexdigest()


@lru_cache(maxsize=1)
def default_universe() -> Universe:
    return load_universe(CONFIG_DIR)
