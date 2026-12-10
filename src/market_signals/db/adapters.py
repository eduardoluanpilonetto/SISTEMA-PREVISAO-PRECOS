"""Adaptadores psycopg: recusam datetime sem fuso em QUALQUER caminho de escrita (RNF-006).

Sem isto, SQL cru (`text()`, `executemany`, cópias em lote) enviaria um datetime ingênuo como
`timestamp` e o PostgreSQL o interpretaria na sessão UTC, em silêncio (ex.: horário BRT
gravado 3 h deslocado).
"""

from datetime import datetime
from typing import Any

from psycopg.adapt import Dumper, PyFormat
from psycopg.types.datetime import DatetimeBinaryDumper, DatetimeDumper

from market_signals.timeutils import NaiveDatetimeError

_MESSAGE = "Datetime sem fuso horário enviado ao banco; use datetime com tzinfo (UTC)."


class StrictDatetimeDumper(DatetimeDumper):
    def upgrade(self, obj: datetime, format: PyFormat) -> Dumper:
        if obj.tzinfo is None or obj.utcoffset() is None:
            raise NaiveDatetimeError(_MESSAGE)
        return self


class StrictDatetimeBinaryDumper(DatetimeBinaryDumper):
    def upgrade(self, obj: datetime, format: PyFormat) -> Dumper:
        if obj.tzinfo is None or obj.utcoffset() is None:
            raise NaiveDatetimeError(_MESSAGE)
        return self


def register_strict_datetime(dbapi_connection: Any, _record: Any = None) -> None:
    """Listener do evento `connect` do SQLAlchemy (ou chamada direta numa conexão psycopg)."""
    adapters = dbapi_connection.adapters
    adapters.register_dumper(datetime, StrictDatetimeDumper)
    adapters.register_dumper(datetime, StrictDatetimeBinaryDumper)
