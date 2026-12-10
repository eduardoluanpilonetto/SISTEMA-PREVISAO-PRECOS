"""Tipos de coluna que impõem as regras de tempo (RNF-006)."""

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

from market_signals.timeutils import ensure_utc


class UTCDateTime(TypeDecorator[datetime]):
    """`timestamptz` que recusa datetime sem fuso na escrita e devolve sempre UTC na leitura."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        return None if value is None else ensure_utc(value)

    def process_result_value(self, value: Any, dialect: Dialect) -> datetime | None:
        return None if value is None else ensure_utc(value)
