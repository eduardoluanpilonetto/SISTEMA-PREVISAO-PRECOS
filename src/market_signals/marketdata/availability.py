"""Convenção de `available_at` (RN-006, ADR-006), a mesma que a carga histórica (US-013) usará.

- Coleta no próprio dia em que o dado ficou disponível -> `available_at` = momento real da
  coleta, não aproximado.
- Coleta posterior -> fechamento + margem, marcado como aproximado:
  - ações (pregão B3): 00:00 de Brasília do dia seguinte ao pregão;
  - cripto (dia UTC): 00:05 UTC do dia seguinte.
- O valor nunca é posterior ao momento real da coleta.
- Vale **só para a 1ª versão** de um dia. Uma correção (versão > 1) é conhecida apenas quando
  coletada: o `CandleStore` grava `available_at = collected_at` e o banco recusa correção
  retroativa (achado 1 do parecer M1A).
"""

from datetime import UTC, date, datetime, time, timedelta

from market_signals.marketdata.candles import DayBasis
from market_signals.timeutils import BRASILIA, ensure_utc

CRYPTO_MARGIN = timedelta(minutes=5)


def approximate_available_at(session_date: date, day_basis: DayBasis) -> datetime:
    next_day = session_date + timedelta(days=1)
    if day_basis is DayBasis.B3_SESSION:
        return datetime.combine(next_day, time(0, 0), tzinfo=BRASILIA).astimezone(UTC)
    return datetime.combine(next_day, time(0, 0), tzinfo=UTC) + CRYPTO_MARGIN


def _collected_on_availability_day(
    session_date: date, day_basis: DayBasis, collected_at: datetime
) -> bool:
    if day_basis is DayBasis.B3_SESSION:
        return collected_at.astimezone(BRASILIA).date() == session_date
    # Cripto: o candle do dia D fica disponível a partir de 00:00 UTC de D+1.
    return collected_at.astimezone(UTC).date() == session_date + timedelta(days=1)


def available_at_for(
    session_date: date, day_basis: DayBasis, collected_at: datetime
) -> tuple[datetime, bool]:
    """(available_at, aproximado) para um candle coletado em `collected_at`."""
    collected_at = ensure_utc(collected_at)
    if _collected_on_availability_day(session_date, day_basis, collected_at):
        return collected_at, False
    return min(approximate_available_at(session_date, day_basis), collected_at), True
