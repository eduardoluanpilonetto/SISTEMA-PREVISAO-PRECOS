"""Formatação pt-BR para a interface (RNF-012) e conversão de fuso para exibição (RNF-006).

Instantes chegam sempre em UTC; a exibição é em horário de Brasília (America/Sao_Paulo) e, para
cripto, também em UTC. Números usam vírgula decimal e ponto como separador de milhar.
Nada aqui calcula métricas (RN-037): só formata valores já calculados.
"""

from datetime import UTC, date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from market_signals.timeutils import ensure_utc

BRASILIA = ZoneInfo("America/Sao_Paulo")
MIN_PRICE_PLACES = 2
MAX_PRICE_PLACES = 8


def _group_ptbr(text: str) -> str:
    """Troca os separadores do formato en-US ('1,234.56') pelos do pt-BR ('1.234,56')."""
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


def format_decimal(value: Decimal, places: int) -> str:
    quantized = value.quantize(Decimal(1).scaleb(-places))
    return _group_ptbr(f"{quantized:,.{places}f}")


def format_price(value: Decimal) -> str:
    """Preço com a precisão da fonte: no mínimo 2 casas, sem zeros à direita além disso."""
    normalized = value.normalize()
    exponent = normalized.as_tuple().exponent
    places = -exponent if isinstance(exponent, int) and exponent < 0 else 0
    places = min(max(places, MIN_PRICE_PLACES), MAX_PRICE_PLACES)
    return format_decimal(value, places)


def format_integer(value: Decimal | int) -> str:
    return _group_ptbr(f"{Decimal(value):,.0f}")


def format_percent(value: Decimal, places: int = 2) -> str:
    """Percentual com sinal explícito: '+1,23%' / '-0,50%' / '0,00%'."""
    text = format_decimal(abs(value), places)
    if value > 0:
        return f"+{text}%"
    if value < 0:
        return f"-{text}%"
    return f"{text}%"


def format_date(value: date) -> str:
    return value.strftime("%d/%m/%Y")


def format_datetime_brasilia(value: datetime) -> str:
    local = ensure_utc(value).astimezone(BRASILIA)
    return f"{local:%d/%m/%Y %H:%M} (Brasília)"


def format_datetime_utc(value: datetime) -> str:
    return f"{ensure_utc(value).astimezone(UTC):%d/%m/%Y %H:%M} UTC"


def format_datetime(value: datetime, *, with_utc: bool = False) -> str:
    """Brasília sempre; UTC junto quando `with_utc` (cripto, RNF-006)."""
    text = format_datetime_brasilia(value)
    return f"{text} · {format_datetime_utc(value)}" if with_utc else text


def format_duration_ms(value: int) -> str:
    seconds = Decimal(value) / 1000
    if seconds < 60:
        return f"{format_decimal(seconds, 1)} s"
    minutes, rest = divmod(int(seconds), 60)
    if minutes < 60:
        return f"{minutes} min {rest:02d} s"
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes:02d} min"


def format_elapsed(start: datetime, now: datetime) -> str:
    delta_ms = int((ensure_utc(now) - ensure_utc(start)).total_seconds() * 1000)
    return format_duration_ms(max(0, delta_ms))
