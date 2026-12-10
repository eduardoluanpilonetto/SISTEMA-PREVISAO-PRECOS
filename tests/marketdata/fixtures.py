"""Fixtures sintéticas da B3 (COTAHIST) e da Binance, calculadas à mão. Só para testes."""

import io
import zipfile
from datetime import date


def cotahist_line(
    day: date,
    symbol: str,
    *,
    open_c: int,
    high_c: int,
    low_c: int,
    close_c: int,
    quantity: int,
    volume_c: int,
    codbdi: str = "02",
    tpmerc: str = "010",
    fatcot: int = 1,
) -> str:
    """Registro 01 no leiaute oficial (245 posições); preços em centavos."""
    line = [" "] * 245

    def put(start_1based: int, value: str) -> None:
        for i, ch in enumerate(value):
            line[start_1based - 1 + i] = ch

    put(1, "01")
    put(3, day.strftime("%Y%m%d"))
    put(11, codbdi)
    put(13, symbol.ljust(12))
    put(25, tpmerc)
    put(28, "EMPRESA".ljust(12))
    put(57, f"{open_c:013d}")
    put(70, f"{high_c:013d}")
    put(83, f"{low_c:013d}")
    put(96, f"{(high_c + low_c) // 2:013d}")
    put(109, f"{close_c:013d}")
    put(148, f"{123:05d}")
    put(153, f"{quantity:018d}")
    put(171, f"{volume_c:018d}")
    put(211, f"{fatcot:07d}")
    return "".join(line)


def cotahist_zip(lines: list[str], name: str = "COTAHIST.TXT") -> bytes:
    header = "00COTAHIST.2026BOVESPA 20261210".ljust(245)
    trailer = "99COTAHIST.2026BOVESPA 20261210".ljust(245)
    content = "\r\n".join([header, *lines, trailer]) + "\r\n"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name, content.encode("latin-1"))
    return buffer.getvalue()
