"""Redator central de segredos para logs e mensagens de erro persistidas.

Mascara credenciais em URLs (`usuario:senha@`), parâmetros sensíveis em query strings ou
pares chave=valor (`apikey=...`, `token=...`) e cabeçalhos `Authorization`. Aplicado no
processador do structlog e antes de gravar `job_runs.error_message`.
"""

import re
from collections.abc import MutableMapping
from typing import Any

MASK = "***"

_SENSITIVE_KEYS = (
    r"api[_-]?key|apikey|access[_-]?token|refresh[_-]?token|token|secret|client[_-]?secret"
    r"|password|passwd|senha|pwd|signature|sig|auth|key"
)
_URL_CREDENTIALS = re.compile(r"(?P<prefix>[a-zA-Z][a-zA-Z0-9+.\-]*://[^:/@\s]+:)[^@/\s]+@")
_KEY_VALUE = re.compile(
    # Nome de chave terminado em palavra sensível (ex.: apikey, x_cg_demo_api_key, job_token).
    rf"(?P<prefix>(?<![\w.-])[\w.-]*?(?:{_SENSITIVE_KEYS})\s*[=:]\s*[\"']?)[^\s&\"',;)]+",
    re.IGNORECASE,
)
_AUTH_HEADER = re.compile(r"(?P<prefix>\b(?:Bearer|Basic|Token)\s+)[A-Za-z0-9._~+/=\-]+")


def redact(text: str) -> str:
    text = _URL_CREDENTIALS.sub(rf"\g<prefix>{MASK}@", text)
    text = _AUTH_HEADER.sub(rf"\g<prefix>{MASK}", text)
    return _KEY_VALUE.sub(rf"\g<prefix>{MASK}", text)


def redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {k: redact_value(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return type(value)(redact_value(v) for v in value)
    return value


def redact_event(
    _logger: Any, _method: str, event_dict: MutableMapping[str, Any]
) -> dict[str, Any]:
    """Processador structlog: deve rodar depois de `format_exc_info` (o traceback vira texto)."""
    return {key: redact_value(value) for key, value in event_dict.items()}
