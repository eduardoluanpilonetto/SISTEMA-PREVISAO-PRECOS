"""Leitura dos dados exibidos pela interface. A interface só lê valores armazenados (RN-037)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class DataUpdate:
    """Última coleta de dados de mercado gravada (indicador global do RF-035)."""

    collected_at: datetime
    source_names: tuple[str, ...]


class GlobalStatusReader(Protocol):
    def last_data_update(self) -> DataUpdate | None: ...


class NoDataReader:
    """Leitor sem banco: nenhuma coleta registrada. Usado em testes de renderização vazia."""

    def last_data_update(self) -> DataUpdate | None:
        return None
