"""Telas de ativos: lista (US-096) e dados do gráfico (US-097).

A variação diária é calculada **no servidor**, a partir dos candles armazenados, sempre pela
mesma função (`daily_change_percent`), para ser idêntica em qualquer tela (D-08: série bruta,
rotulada "bruta, sem ajuste de proventos"). O navegador não calcula nada.
"""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from market_signals.marketdata.candles import DayBasis, StoredCandle
from market_signals.universe import Asset, AssetClass, AssetRole, Source, Universe
from market_signals.web.formatting import (
    format_date,
    format_datetime,
    format_integer,
    format_price,
)
from market_signals.web.read_model import MarketReader

CLASS_LABELS = {AssetClass.EQUITY: "Ação", AssetClass.CRYPTO: "Cripto"}
GROUP_LABELS = {
    AssetRole.UNIVERSE: "Ações B3 — universo do MVP",
    AssetRole.VISUALIZATION: "Cripto — fonte provisória (só visualização)",
}


def daily_change_percent(last_close: Decimal, previous_close: Decimal) -> Decimal | None:
    """Variação percentual bruta do último fechamento sobre o anterior armazenado."""
    if previous_close == 0:
        return None
    return (last_close - previous_close) / previous_close * 100


def display_validation(asset: Asset, candle: StoredCandle) -> str:
    """Selo exibido: 'provisional' para BTC/ETH (D-10); senão o estado de validação (D-09)."""
    if asset.role is AssetRole.VISUALIZATION:
        return "provisional"
    return candle.validation_status.value


@dataclass(frozen=True)
class AssetRow:
    asset: Asset
    symbol: str
    class_label: str
    group: str
    source: Source
    last: StoredCandle | None
    previous: StoredCandle | None
    change_pct: Decimal | None
    validation: str | None

    @property
    def is_crypto(self) -> bool:
        return self.asset.asset_class is AssetClass.CRYPTO


def build_asset_row(universe: Universe, reader: MarketReader, asset: Asset) -> AssetRow:
    source = universe.source(asset.primary_source)
    candles = reader.last_candles(asset.id, source.id, 2)
    last = candles[0] if candles else None
    previous = candles[1] if len(candles) > 1 else None
    change = daily_change_percent(last.close, previous.close) if last and previous else None
    return AssetRow(
        asset=asset,
        symbol=asset.current_ticker.symbol,
        class_label=CLASS_LABELS[asset.asset_class],
        group=GROUP_LABELS[asset.role],
        source=source,
        last=last,
        previous=previous,
        change_pct=change,
        validation=display_validation(asset, last) if last else None,
    )


def build_asset_rows(universe: Universe, reader: MarketReader) -> list[AssetRow]:
    """Uma linha por ativo cadastrado, na ordem do arquivo de universo; ações antes de cripto."""
    rows = [build_asset_row(universe, reader, a) for a in universe.displayable_assets()]
    return sorted(rows, key=lambda r: 0 if r.asset.role is AssetRole.UNIVERSE else 1)


def _time_ms(day: date) -> int:
    return int(datetime.combine(day, datetime.min.time(), tzinfo=UTC).timestamp())


def chart_payload(asset: Asset, source: Source, candles: list[StoredCandle]) -> dict[str, Any]:
    """Dados do gráfico: só o que está armazenado, já formatado em pt-BR para a dica.

    Dias sem candle simplesmente não aparecem (sem interpolação). `time` é o dia como
    timestamp UTC (o gráfico usa escala de dias, sem fuso). Os números em `float` servem só
    para posicionar o desenho; os valores exibidos ao usuário vêm de `tip`, formatados a partir
    do `Decimal` armazenado.
    """
    crypto = asset.asset_class is AssetClass.CRYPTO
    points = []
    for c in candles:
        points.append(
            {
                "time": _time_ms(c.session_date),
                "open": float(c.open),
                "high": float(c.high),
                "low": float(c.low),
                "close": float(c.close),
                "volume": float(c.volume),
                "tip": {
                    "date": format_date(c.session_date) + (" (dia UTC)" if crypto else ""),
                    "open": format_price(c.open),
                    "high": format_price(c.high),
                    "low": format_price(c.low),
                    "close": format_price(c.close),
                    "volume": format_integer(c.volume) if not crypto else format_price(c.volume),
                    "source": source.name,
                    "available_at": format_datetime(c.available_at, with_utc=crypto),
                    "approximate": c.available_at_approximate,
                    "version": c.version,
                },
            }
        )
    return {
        "asset_id": asset.id,
        "symbol": asset.current_ticker.symbol,
        "utc_axis": crypto,
        "day_basis": DayBasis.UTC_DAY.value if crypto else DayBasis.B3_SESSION.value,
        "candles": points,
    }
