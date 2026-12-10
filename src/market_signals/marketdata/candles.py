"""Armazenamento ponto no tempo de candles D1 com versões (US-008; RN-002, RN-006, RF-008).

Regras:
- cada gravação é uma **versão**; uma correção da fonte gera versão nova e a anterior fica
  armazenada (tabela somente-inserção, RNF-003);
- regravar o mesmo conteúdo não gera nada (idempotência por comparação com a versão mais
  recente, sob trava transacional por ativo e fonte, mais chave natural única com
  `ON CONFLICT DO NOTHING`, ADR-001);
- consulta "as of" X: para cada dia, a versão mais recente com `available_at <= X`;
- uma **correção** (versão > 1) é conhecida só quando coletada: o `CandleStore` grava
  `available_at = collected_at`, não aproximado, ignorando a convenção aproximada (que vale só
  para a 1ª versão do dia, ADR-006). O banco recusa versão nova retroativa (migração 0005);
- toda versão nasce "não validada"; a consulta de dados válidos só devolve dias cuja versão
  vigente tem decisão "valid" (US-010). Sem decisão, nada é devolvido;
- o mesmo modelo serve ações (pregão B3, data local) e cripto (dia UTC, RN-002).
"""

import hashlib
import uuid
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from enum import StrEnum
from itertools import groupby
from typing import Any

from sqlalchemy import Connection, Engine, Row, text

from market_signals.timeutils import ensure_utc, utc_now


class DayBasis(StrEnum):
    B3_SESSION = "b3_session"  # pregão regular da B3 na data local (America/Sao_Paulo)
    UTC_DAY = "utc_day"  # 00:00:00 a 23:59:59 UTC (cripto)


class ValidationStatus(StrEnum):
    NOT_VALIDATED = "not_validated"
    VALID = "valid"
    QUARANTINED = "quarantined"


def utc_day_interval(session_date: date) -> tuple[datetime, datetime]:
    """Intervalo do candle de cripto do dia (RN-002): 00:00:00Z a 23:59:59Z."""
    start = datetime.combine(session_date, time(0, 0, 0), tzinfo=UTC)
    return start, start + timedelta(days=1, seconds=-1)


@dataclass(frozen=True)
class CandleInput:
    asset_id: str
    source_id: str
    session_date: date
    day_basis: DayBasis
    source_symbol: str
    quote_currency: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    quote_volume: Decimal | None
    available_at: datetime
    available_at_approximate: bool
    collected_at: datetime

    def __post_init__(self) -> None:
        for name in ("open", "high", "low", "close", "volume"):
            if not isinstance(getattr(self, name), Decimal):
                raise TypeError(f"{name} deve ser Decimal (precisão da fonte, sem float).")
        if self.quote_volume is not None and not isinstance(self.quote_volume, Decimal):
            raise TypeError("quote_volume deve ser Decimal.")
        object.__setattr__(self, "available_at", ensure_utc(self.available_at))
        object.__setattr__(self, "collected_at", ensure_utc(self.collected_at))
        if self.available_at > self.collected_at:
            raise ValueError("available_at não pode ser posterior ao momento da coleta.")

    def content_sha256(self) -> str:
        """Hash dos valores (não da formatação): '45.30' e '45.3' são o mesmo conteúdo."""
        parts = [self.open, self.high, self.low, self.close, self.volume, self.quote_volume]
        canonical = "|".join("" if v is None else format(v.normalize(), "f") for v in parts)
        return hashlib.sha256(canonical.encode()).hexdigest()


@dataclass(frozen=True)
class StoredCandle:
    id: int
    asset_id: str
    source_id: str
    session_date: date
    day_basis: DayBasis
    version: int
    source_symbol: str
    quote_currency: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    quote_volume: Decimal | None
    available_at: datetime
    available_at_approximate: bool
    collected_at: datetime
    run_id: uuid.UUID | None
    validation_status: ValidationStatus


@dataclass
class WriteSummary:
    new_candles: int = 0
    new_versions: int = 0
    unchanged: int = 0
    per_asset: dict[str, int] = field(default_factory=dict)

    @property
    def written(self) -> int:
        return self.new_candles + self.new_versions


_LATEST_VERSION_SQL = text(
    """
    SELECT DISTINCT ON (session_date) session_date, version, content_sha256
    FROM candle_versions
    WHERE asset_id = :asset_id AND source_id = :source_id AND session_date = ANY(:dates)
    ORDER BY session_date, version DESC
    """
)

_INSERT_SQL = text(
    """
    INSERT INTO candle_versions (
        asset_id, source_id, session_date, day_basis, version, source_symbol, quote_currency,
        open, high, low, close, volume, quote_volume, available_at, available_at_approximate,
        collected_at, run_id, content_sha256
    ) VALUES (
        :asset_id, :source_id, :session_date, :day_basis, :version, :source_symbol,
        :quote_currency, :open, :high, :low, :close, :volume, :quote_volume, :available_at,
        :available_at_approximate, :collected_at, :run_id, :content_sha256
    )
    ON CONFLICT ON CONSTRAINT uq_candle_versions_natural DO NOTHING
    """
)

# Versão vigente por dia "como conhecida em" :as_of, com o estado de validação conhecido em
# :as_of (última decisão com decided_at <= :as_of; sem decisão = não validada).
_AS_OF_SQL = """
    WITH current AS (
        SELECT DISTINCT ON (session_date) *
        FROM candle_versions
        WHERE asset_id = :asset_id AND source_id = :source_id
          AND available_at <= :as_of
          AND session_date >= :start AND session_date <= :end
        ORDER BY session_date, version DESC
    )
    SELECT c.*, COALESCE(v.status, 'not_validated') AS validation_status
    FROM current c
    LEFT JOIN LATERAL (
        SELECT status FROM candle_validations
        WHERE candle_version_id = c.id AND decided_at <= :as_of
        ORDER BY decided_at DESC, id DESC
        LIMIT 1
    ) v ON true
    {valid_filter}
    ORDER BY c.session_date
"""


def row_to_candle(row: Row[Any]) -> StoredCandle:
    data = row._asdict()
    return StoredCandle(
        id=data["id"],
        asset_id=data["asset_id"],
        source_id=data["source_id"],
        session_date=data["session_date"],
        day_basis=DayBasis(data["day_basis"]),
        version=data["version"],
        source_symbol=data["source_symbol"],
        quote_currency=data["quote_currency"],
        open=data["open"],
        high=data["high"],
        low=data["low"],
        close=data["close"],
        volume=data["volume"],
        quote_volume=data["quote_volume"],
        available_at=ensure_utc(data["available_at"]),
        available_at_approximate=data["available_at_approximate"],
        collected_at=ensure_utc(data["collected_at"]),
        run_id=data["run_id"],
        validation_status=ValidationStatus(data["validation_status"]),
    )


class CandleStore:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def write(
        self, candles: Iterable[CandleInput], run_id: uuid.UUID | None = None
    ) -> WriteSummary:
        """Grava versões novas; uma transação por (ativo, fonte)."""
        summary = WriteSummary()
        ordered = sorted(candles, key=lambda c: (c.asset_id, c.source_id, c.session_date))
        for (asset_id, source_id), group in groupby(
            ordered, key=lambda c: (c.asset_id, c.source_id)
        ):
            batch = list(group)
            if len({c.session_date for c in batch}) != len(batch):
                raise ValueError(f"Dia repetido no mesmo lote para {asset_id}/{source_id}.")
            with self._engine.begin() as conn:
                written = self._write_series(conn, asset_id, source_id, batch, run_id, summary)
            summary.per_asset[asset_id] = summary.per_asset.get(asset_id, 0) + written
        return summary

    @staticmethod
    def _write_series(
        conn: Connection,
        asset_id: str,
        source_id: str,
        batch: Sequence[CandleInput],
        run_id: uuid.UUID | None,
        summary: WriteSummary,
    ) -> int:
        # Serializa escritores da mesma série: o cálculo de "próxima versão" fica consistente.
        conn.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"),
            {"k": f"candle_versions:{asset_id}:{source_id}"},
        )
        latest = {
            row.session_date: (row.version, row.content_sha256)
            for row in conn.execute(
                _LATEST_VERSION_SQL,
                {
                    "asset_id": asset_id,
                    "source_id": source_id,
                    "dates": [c.session_date for c in batch],
                },
            )
        }
        written = 0
        for candle in batch:
            digest = candle.content_sha256()
            previous = latest.get(candle.session_date)
            if previous is not None and previous[1] == digest:
                summary.unchanged += 1
                continue
            version = 1 if previous is None else previous[0] + 1
            available_at, approximate = candle.available_at, candle.available_at_approximate
            if version > 1:
                # Correção (RN-006, ADR-006): só passa a existir quando foi coletada. A convenção
                # aproximada vale apenas para a 1ª versão do dia; nunca herdar instante retroativo.
                available_at, approximate = candle.collected_at, False
            result = conn.execute(
                _INSERT_SQL,
                {
                    "asset_id": asset_id,
                    "source_id": source_id,
                    "session_date": candle.session_date,
                    "day_basis": candle.day_basis.value,
                    "version": version,
                    "source_symbol": candle.source_symbol,
                    "quote_currency": candle.quote_currency,
                    "open": candle.open,
                    "high": candle.high,
                    "low": candle.low,
                    "close": candle.close,
                    "volume": candle.volume,
                    "quote_volume": candle.quote_volume,
                    "available_at": available_at,
                    "available_at_approximate": approximate,
                    "collected_at": candle.collected_at,
                    "run_id": run_id,
                    "content_sha256": digest,
                },
            )
            if result.rowcount != 1:
                summary.unchanged += 1
                continue
            written += 1
            if previous is None:
                summary.new_candles += 1
            else:
                summary.new_versions += 1
        return written

    def _query(
        self,
        asset_id: str,
        source_id: str,
        as_of: datetime,
        start: date | None,
        end: date | None,
        *,
        only_valid: bool,
    ) -> list[StoredCandle]:
        sql = _AS_OF_SQL.format(valid_filter="WHERE v.status = 'valid'" if only_valid else "")
        params = {
            "asset_id": asset_id,
            "source_id": source_id,
            "as_of": ensure_utc(as_of),
            "start": start or date.min,
            "end": end or date.max,
        }
        with self._engine.connect() as conn:
            return [row_to_candle(row) for row in conn.execute(text(sql), params)]

    def as_of(
        self,
        asset_id: str,
        source_id: str,
        as_of: datetime,
        start: date | None = None,
        end: date | None = None,
    ) -> list[StoredCandle]:
        """Todas as versões vigentes "como conhecidas em" `as_of`, validadas ou não (exibição)."""
        return self._query(asset_id, source_id, as_of, start, end, only_valid=False)

    def latest(
        self, asset_id: str, source_id: str, start: date | None = None, end: date | None = None
    ) -> list[StoredCandle]:
        """Estado atual (as of agora). Para exibição; nunca para modelo, sinal ou apuração."""
        return self.as_of(asset_id, source_id, utc_now(), start, end)

    def valid_as_of(
        self,
        asset_id: str,
        source_id: str,
        as_of: datetime,
        start: date | None = None,
        end: date | None = None,
    ) -> list[StoredCandle]:
        """Consulta de dados válidos (features, treino, sinais): só versões com decisão 'valid'.

        Se a versão vigente em `as_of` não estiver validada, o dia não é devolvido (não cai para
        uma versão anterior que tenha sido validada).
        """
        return self._query(asset_id, source_id, as_of, start, end, only_valid=True)

    def versions(self, asset_id: str, source_id: str, session_date: date) -> list[StoredCandle]:
        """Todas as versões de um dia, da mais antiga para a mais recente (auditoria)."""
        sql = text(
            """
            SELECT c.*, COALESCE(v.status, 'not_validated') AS validation_status
            FROM candle_versions c
            LEFT JOIN LATERAL (
                SELECT status FROM candle_validations
                WHERE candle_version_id = c.id ORDER BY decided_at DESC, id DESC LIMIT 1
            ) v ON true
            WHERE asset_id = :a AND source_id = :s AND session_date = :d ORDER BY version
            """
        )
        with self._engine.connect() as conn:
            rows = conn.execute(sql, {"a": asset_id, "s": source_id, "d": session_date})
            return [row_to_candle(row) for row in rows]
