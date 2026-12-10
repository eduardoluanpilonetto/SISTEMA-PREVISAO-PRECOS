"""Fonte B3 — Séries Históricas (COTAHIST): planejamento de arquivos e leitura (ADR-006).

Leiaute oficial (`SeriesHistoricas_Layout.pdf`), registro tipo 01, posições 1-based:
DATPRE 3-10, CODBDI 11-12, CODNEG 13-24, TPMERC 25-27, PREABE 57-69, PREMAX 70-82,
PREMIN 83-95, PREULT 109-121 (preços com 2 casas implícitas), TOTNEG 148-152,
QUATOT 153-170 (quantidade), VOLTOT 171-188 (financeiro, 2 casas), FATCOT 211-217.

Só lote padrão (CODBDI 02) do mercado à vista (TPMERC 010). Preços **brutos**, na precisão da
fonte (centavos), divididos pelo fator de cotação quando FATCOT > 1 (preço por ação).
Nada é ajustado, preenchido ou interpolado.
"""

import io
import zipfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import StrEnum

BASE_URL = "https://bvmf.bmfbovespa.com.br/InstDados/SerHist/"
SOURCE_ID = "b3_cotahist"
FIRST_MONTHLY_YEAR = 2024  # antes disso só há arquivo anual (M012010 responde 404)
_CENTS = Decimal("0.01")


class FileKind(StrEnum):
    DAILY = "D"
    MONTHLY = "M"
    ANNUAL = "A"


@dataclass(frozen=True)
class CotahistFile:
    kind: FileKind
    first_day: date
    last_day: date

    @property
    def name(self) -> str:
        if self.kind is FileKind.DAILY:
            return f"COTAHIST_D{self.first_day:%d%m%Y}.ZIP"
        if self.kind is FileKind.MONTHLY:
            return f"COTAHIST_M{self.first_day:%m%Y}.ZIP"
        return f"COTAHIST_A{self.first_day:%Y}.ZIP"

    @property
    def url(self) -> str:
        return BASE_URL + self.name

    @property
    def is_final(self) -> bool:
        """Arquivos diário e mensal de período fechado não mudam; o anual do ano corrente muda."""
        return self.kind is not FileKind.ANNUAL


@dataclass(frozen=True)
class CotahistRecord:
    session_date: date
    symbol: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    trades: int
    quantity: Decimal
    financial_volume: Decimal


def _month_end(day: date) -> date:
    first_next = (day.replace(day=1) + timedelta(days=32)).replace(day=1)
    return first_next - timedelta(days=1)


def plan_files(start: date, end: date, today: date) -> list[CotahistFile]:
    """Arquivos que cobrem [start, end] (end limitado a `today`): anual para anos antes de
    2024, mensal para meses fechados desde 2024 e diário para o mês corrente. Fins de semana
    são pulados (sem pregão); feriados aparecem como arquivo diário não publicado (404)."""
    end = min(end, today)
    if start > end:
        return []
    files: list[CotahistFile] = []
    day = start
    while day <= end:
        month_last = _month_end(day)
        if day.year < FIRST_MONTHLY_YEAR:
            year_last = date(day.year, 12, 31)
            files.append(CotahistFile(FileKind.ANNUAL, date(day.year, 1, 1), year_last))
            day = year_last + timedelta(days=1)
        elif month_last < today.replace(day=1):
            files.append(CotahistFile(FileKind.MONTHLY, day.replace(day=1), month_last))
            day = month_last + timedelta(days=1)
        else:
            if day.weekday() < 5:
                files.append(CotahistFile(FileKind.DAILY, day, day))
            day += timedelta(days=1)
    return files


def annual_fallback(file: CotahistFile) -> CotahistFile:
    """Arquivo anual que contém o mês, quando o mensal não existe na B3."""
    year = file.first_day.year
    return CotahistFile(FileKind.ANNUAL, date(year, 1, 1), date(year, 12, 31))


def _price(raw: str) -> Decimal:
    return Decimal(int(raw)) * _CENTS


def parse_line(line: str) -> CotahistRecord | None:
    """Registro de lote padrão do mercado à vista, ou None para os demais registros."""
    if line[0:2] != "01" or line[10:12] != "02" or line[24:27] != "010":
        return None
    factor = Decimal(int(line[210:217]))
    if factor <= 0:
        raise ValueError(f"FATCOT inválido na linha: {line[:40]!r}")
    return CotahistRecord(
        session_date=date(int(line[2:6]), int(line[6:8]), int(line[8:10])),
        symbol=line[12:24].strip(),
        open=_price(line[56:69]) / factor,
        high=_price(line[69:82]) / factor,
        low=_price(line[82:95]) / factor,
        close=_price(line[108:121]) / factor,
        trades=int(line[147:152]),
        quantity=Decimal(int(line[152:170])),
        financial_volume=_price(line[170:188]),
    )


def validate_zip(content: bytes) -> None:
    """Confere que a resposta é um ZIP da B3 com exatamente um .TXT (antes de ir para o cache)."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            names = [n for n in archive.namelist() if n.upper().endswith(".TXT")]
            bad = archive.testzip() if len(content) < 50_000_000 else None
    except zipfile.BadZipFile as exc:
        raise ValueError(f"não é um ZIP válido ({len(content)} bytes)") from exc
    if len(names) != 1:
        raise ValueError(f"ZIP com conteúdo inesperado: {names}")
    if bad is not None:
        raise ValueError(f"ZIP corrompido no membro {bad}")


def read_records(
    zip_bytes: bytes, wanted: Callable[[str, date], bool], first_day: date, last_day: date
) -> Iterator[CotahistRecord]:
    """Lê o ZIP em fluxo (o anual tem ~850 MB descompactado) e devolve só o que interessa."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        names = [n for n in archive.namelist() if n.upper().endswith(".TXT")]
        if len(names) != 1:
            raise ValueError(f"ZIP da B3 com conteúdo inesperado: {archive.namelist()}")
        with archive.open(names[0]) as raw:
            for line in io.TextIOWrapper(raw, encoding="latin-1", newline=""):
                # Filtro barato antes de decodificar a linha inteira.
                if line[0:2] != "01" or line[10:12] != "02" or line[24:27] != "010":
                    continue
                symbol = line[12:24].strip()
                day = date(int(line[2:6]), int(line[6:8]), int(line[8:10]))
                if not (first_day <= day <= last_day) or not wanted(symbol, day):
                    continue
                record = parse_line(line)
                if record is not None:
                    yield record
