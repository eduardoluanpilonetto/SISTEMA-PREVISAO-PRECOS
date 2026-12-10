"""Regras de tempo: todo instante é armazenado e manipulado em UTC com fuso explícito (RNF-006)."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

# Fuso de exibição e do pregão da B3 (RN-002, RNF-006). No Windows depende do pacote tzdata.
BRASILIA = ZoneInfo("America/Sao_Paulo")


class NaiveDatetimeError(ValueError):
    """Datetime sem fuso horário: proibido, pois torna ambíguo o instante real."""


def utc_now() -> datetime:
    return datetime.now(UTC)


def ensure_utc(value: datetime) -> datetime:
    """Converte um datetime com fuso para UTC; recusa datetime ingênuo (sem tzinfo)."""
    if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
        raise NaiveDatetimeError(
            "Datetime sem fuso horário recusado; informe o fuso explicitamente (ex.: UTC)."
        )
    return value.astimezone(UTC)


def to_iso_utc(value: datetime) -> str:
    """Serializa em ISO-8601 com sufixo +00:00."""
    return ensure_utc(value).isoformat()
