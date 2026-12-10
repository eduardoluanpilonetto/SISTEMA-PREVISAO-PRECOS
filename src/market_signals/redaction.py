"""Redator central de segredos para logs e mensagens de erro persistidas.

Mascara:
- credenciais em URLs (`usuario:senha@host`, inclusive senha com `@`);
- pares chave=valor com nome sensível (`apikey=...`, `token: ...`), com ou sem aspas em volta
  do nome (repr de dict, JSON) e na forma codificada em URL (`client_secret%3D...`);
- cabeçalhos de autorização (`Bearer`, `Basic`, `Token`, em qualquer caixa);
- em estruturas (campos de log, dicts aninhados), o **valor** de todo campo cujo **nome** é
  sensível, qualquer que seja o conteúdo.

Aplicado no processador do structlog e antes de gravar `job_runs.error_message`.
Falsos positivos inofensivos são aceitos (ex.: `primary_key=***`).
"""

import re
from collections.abc import Mapping, MutableMapping
from typing import Any

MASK = "***"

_SENSITIVE_KEYS = (
    r"api[_-]?key|apikey|access[_-]?token|refresh[_-]?token|token|secret|client[_-]?secret"
    r"|password|passwd|senha|pwd|signature|sig|authorization|auth|cookie|credentials?|key"
)
# Nome de campo sensível: termina numa palavra sensível (ex.: x_cg_demo_api_key, X-API-Key).
_SENSITIVE_NAME = re.compile(rf"[\w.-]*?(?:{_SENSITIVE_KEYS})", re.IGNORECASE)

# Último `@` antes do primeiro `/` do endereço: cobre senha com `@`.
_URL_CREDENTIALS = re.compile(r"(?P<prefix>[a-zA-Z][a-zA-Z0-9+.\-]*://[^:/@\s]+:)[^/\s]+@")
_SEPARATOR = r"(?:[=:]|%3[Dd]|%3[Aa])"
_KEY_VALUE = re.compile(
    rf"(?P<prefix>(?<![\w.-])[\"']?[\w.-]*?(?:{_SENSITIVE_KEYS})[\"']?\s*{_SEPARATOR}\s*[\"']?)"
    r"(?:(?!%26)[^\s&\"',;)}\]])+",
    re.IGNORECASE,
)
_AUTH_HEADER = re.compile(
    r"(?P<prefix>\b(?:Bearer|Basic|Token)\s+)[A-Za-z0-9._~+/=\-]+", re.IGNORECASE
)


def redact(text: str) -> str:
    text = _URL_CREDENTIALS.sub(rf"\g<prefix>{MASK}@", text)
    text = _AUTH_HEADER.sub(rf"\g<prefix>{MASK}", text)
    return _KEY_VALUE.sub(rf"\g<prefix>{MASK}", text)


def is_sensitive_name(name: object) -> bool:
    return isinstance(name, str) and _SENSITIVE_NAME.fullmatch(name) is not None


def redact_value(value: Any) -> Any:
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, Mapping):
        return {
            k: (MASK if is_sensitive_name(k) and v is not None else redact_value(v))
            for k, v in value.items()
        }
    if isinstance(value, list | tuple):
        return type(value)(redact_value(v) for v in value)
    return value


def redact_event(
    _logger: Any, _method: str, event_dict: MutableMapping[str, Any]
) -> dict[str, Any]:
    """Processador structlog: deve rodar depois de `format_exc_info` (o traceback vira texto).

    O campo `event` (nome do evento) nunca é mascarado pelo nome, só pelo conteúdo.
    """
    return {
        key: (
            MASK
            if key != "event" and is_sensitive_name(key) and value is not None
            else redact_value(value)
        )
        for key, value in event_dict.items()
    }
