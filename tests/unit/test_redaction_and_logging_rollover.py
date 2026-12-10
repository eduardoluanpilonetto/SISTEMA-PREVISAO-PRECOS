import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import pytest

from market_signals import logging_setup
from market_signals.logging_setup import configure_logging, get_logger
from market_signals.redaction import redact, redact_value
from market_signals.runtime import runtime_info


@pytest.mark.parametrize(
    ("raw", "secret", "kept"),
    [
        # Credenciais falsas montadas em partes para não disparar o detector de segredos.
        ("postgresql://app:" + "s3nh4F0rte" + "@127.0.0.1:5432/sinais", "s3nh4F0rte", "127.0.0.1"),
        ("https://x.com/api?apikey=" + "ZYXWVU987" + "&symbol=PETR4", "ZYXWVU987", "symbol=PETR4"),
        ("https://x.com/api?api_key=QWERTY789", "QWERTY789", "x.com"),
        ("https://x.com/?x_cg_demo_api_key=CG-123456", "CG-123456", "x.com"),
        ("token=tok_987654 status=401", "tok_987654", "status=401"),
        ("Authorization: Bearer eyJhbGciOi.abc.def", "eyJhbGciOi", "Authorization"),
        ("password: " + "'minhaSenha!'", "minhaSenha", "password"),
        ("signature=a1b2c3d4&timestamp=1700000000", "a1b2c3d4", "timestamp=1700000000"),
    ],
)
def test_redact_masks_secrets_and_keeps_context(raw: str, secret: str, kept: str) -> None:
    result = redact(raw)
    assert secret not in result
    assert kept in result
    assert "***" in result


def test_redact_leaves_ordinary_text_alone() -> None:
    text = "job example.heartbeat processou 5 itens; items_processed=5 status=succeeded"
    assert redact(text) == text


def test_redact_value_walks_structures() -> None:
    value = {"url": "https://u:" + "pw123456" + "@h/x", "n": 3, "l": ["token=" + "zzz999"]}
    assert redact_value(value) == {"url": "https://u:***@h/x", "n": 3, "l": ["token=***"]}


def test_logs_are_redacted_including_exceptions(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    log = get_logger("t")
    log.info("chamada", url="https://api.x.com/v1?apikey=SEGREDO123")
    try:
        raise RuntimeError("falha em https://api.x.com/v1?token=SEGREDO456")
    except RuntimeError:
        log.exception("erro")
    for handler in logging.getLogger().handlers:
        handler.flush()
    content = "".join(p.read_text("utf-8") for p in tmp_path.glob("*.jsonl"))
    assert "SEGREDO123" not in content and "SEGREDO456" not in content
    assert content.count("***") >= 2


def test_log_file_rolls_over_at_utc_midnight(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = {"value": datetime(2026, 12, 10, 23, 59, 59, tzinfo=UTC)}
    monkeypatch.setattr(logging_setup, "utc_now", lambda: now["value"])
    configure_logging(tmp_path)
    log = get_logger("t")
    log.info("antes_da_meia_noite")
    now["value"] = datetime(2026, 12, 11, 0, 0, 1, tzinfo=UTC)
    log.info("depois_da_meia_noite")

    day1 = tmp_path / "app-2026-12-10.jsonl"
    day2 = tmp_path / "app-2026-12-11.jsonl"
    assert [json.loads(x)["event"] for x in day1.read_text("utf-8").splitlines()] == [
        "antes_da_meia_noite"
    ]
    assert [json.loads(x)["event"] for x in day2.read_text("utf-8").splitlines()] == [
        "depois_da_meia_noite"
    ]


def test_runtime_reports_git_dirty_flag() -> None:
    assert runtime_info()["git_dirty"] in (True, False, None)


# --- US-091 / achado N3: um teste por falso negativo apontado no re-review da US-001 ---


def _log_content(tmp_path: Path) -> str:
    for handler in logging.getLogger().handlers:
        handler.flush()
    return "".join(p.read_text("utf-8") for p in tmp_path.glob("*.jsonl"))


def test_n3_log_field_with_sensitive_name_is_masked(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    get_logger("t").info("chamada", api_key="ABC" + "123XYZ", items_processed=5)
    content = _log_content(tmp_path)
    assert "ABC123XYZ" not in content
    assert '"api_key": "***"' in content
    assert '"items_processed": 5' in content


def test_n3_nested_field_with_sensitive_name_is_masked(tmp_path: Path) -> None:
    configure_logging(tmp_path)
    get_logger("t").info("chamada", params={"nested": {"token": "T0K" + "3N99"}, "symbol": "X"})
    content = _log_content(tmp_path)
    assert "T0K3N99" not in content
    assert '"symbol": "X"' in content


@pytest.mark.parametrize(
    ("raw", "secret"),
    [
        ("params={'api_key': '" + "ABCD1234" + "'}", "ABCD1234"),
        ('{"apikey": "' + "EFGH5678" + '"}', "EFGH5678"),
        ("headers={'X-API-Key': '" + "IJKL9012" + "'}", "IJKL9012"),
    ],
    ids=["repr-api_key", "json-apikey", "repr-x-api-key"],
)
def test_n3_quoted_key_in_repr_or_json_is_masked(raw: str, secret: str) -> None:
    result = redact(raw)
    assert secret not in result
    assert "***" in result


def test_n3_lowercase_bearer_is_masked() -> None:
    raw = "{'Authorization': 'bearer " + "tokXYZ789.qrs" + "'}"
    result = redact(raw)
    assert "tokXYZ789" not in result


def test_n3_url_encoded_secret_is_masked() -> None:
    raw = "GET /oauth?client_secret%3D" + "S3CR3TV4L" + "%26scope%3Dread"
    result = redact(raw)
    assert "S3CR3TV4L" not in result
    assert "scope%3Dread" in result


def test_n3_url_password_with_at_sign_is_fully_masked() -> None:
    raw = "postgresql://u:" + "p@ss@w0rd" + "@db.local:5432/sinais"
    result = redact(raw)
    assert "ss@w0rd" not in result and "p@ss" not in result
    assert result == "postgresql://u:***@db.local:5432/sinais"


def test_n3_error_message_persisted_is_redacted() -> None:
    """`job_runs.error_message` passa pelo mesmo redator (runner usa `redact`)."""
    from market_signals.jobs.runner import MAX_ERROR_MESSAGE_LENGTH

    raw = "HTTPError: params={'apikey': '" + "QQQ777" + "'}"
    assert "QQQ777" not in redact(raw)[:MAX_ERROR_MESSAGE_LENGTH]


@pytest.mark.parametrize(
    "text",
    [
        "items_processed=5 status=succeeded",
        'duplicate key value violates unique constraint "uq_candle_versions_natural" '
        "DETAIL:  Key (asset_id, source_id, session_date, version)=(petr4, b3, 2026-11-03, 1) "
        "already exists.",
        'connection failed: FATAL:  password authentication failed for user "sinais_app"',
    ],
    ids=["items", "pg-duplicate-key", "pg-auth"],
)
def test_n3_ordinary_text_stays_readable(text: str) -> None:
    assert redact(text) == text


def test_redact_value_masks_by_name_but_keeps_none() -> None:
    assert redact_value({"password": None, "secret": 42, "n": 1}) == {
        "password": None,
        "secret": "***",
        "n": 1,
    }
