"""Logs estruturados em JSON (RNF-009), com timestamp UTC explícito e contexto de run_id.

Regras: nunca registrar dados pessoais; segredos são mascarados pelo redator central
(`market_signals.redaction`) antes de qualquer saída.
"""

import logging
import sys
from datetime import date
from pathlib import Path
from typing import Any

import structlog

from market_signals.redaction import redact_event
from market_signals.timeutils import utc_now

_SHARED_PROCESSORS: list[Any] = [
    structlog.contextvars.merge_contextvars,
    structlog.stdlib.add_log_level,
    structlog.stdlib.add_logger_name,
    structlog.processors.TimeStamper(fmt="iso", utc=True, key="timestamp"),
]


def log_file_path(log_dir: Path, day: date | None = None) -> Path:
    """Um arquivo JSONL por dia UTC; arquivos nunca são apagados pela aplicação (RNF-013)."""
    return log_dir / f"app-{(day or utc_now().date()):%Y-%m-%d}.jsonl"


class DailyUtcFileHandler(logging.Handler):
    """Escreve em `app-AAAA-MM-DD.jsonl` do dia UTC corrente, trocando de arquivo na virada.

    Não renomeia arquivos (no Windows, renomear arquivo aberto por outro processo falha);
    apenas abre o arquivo do novo dia em modo de acréscimo.
    """

    def __init__(self, log_dir: Path) -> None:
        super().__init__()
        self._log_dir = log_dir
        self._day: date | None = None
        self._stream: Any = None

    def _stream_for_today(self) -> Any:
        today = utc_now().date()
        if self._stream is None or today != self._day:
            if self._stream is not None:
                self._stream.close()
            self._stream = log_file_path(self._log_dir, today).open("a", encoding="utf-8")
            self._day = today
        return self._stream

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            with self.lock:  # type: ignore[union-attr]
                stream = self._stream_for_today()
                stream.write(message + "\n")
                stream.flush()
        except Exception:
            self.handleError(record)

    def close(self) -> None:
        with self.lock:  # type: ignore[union-attr]
            if self._stream is not None:
                self._stream.close()
                self._stream = None
        super().close()


def configure_logging(log_dir: Path | None, level: str = "INFO") -> None:
    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=_SHARED_PROCESSORS,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.format_exc_info,
            redact_event,
            structlog.processors.JSONRenderer(ensure_ascii=False),
        ],
    )
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stderr)]
    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        handlers.append(DailyUtcFileHandler(log_dir))

    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()
    for handler in handlers:
        handler.setFormatter(formatter)
        root.addHandler(handler)
    root.setLevel(level.upper())

    structlog.configure(
        processors=[*_SHARED_PROCESSORS, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=False,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    logger: structlog.stdlib.BoundLogger = structlog.stdlib.get_logger(name)
    return logger
