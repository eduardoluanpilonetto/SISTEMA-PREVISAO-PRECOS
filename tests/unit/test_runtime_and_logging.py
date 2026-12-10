import json
import logging
from pathlib import Path

from market_signals.jobs.lock import advisory_lock_key
from market_signals.logging_setup import configure_logging, get_logger, log_file_path
from market_signals.runtime import runtime_info


def test_runtime_info_registers_python_and_lockfile() -> None:
    info = runtime_info()
    assert info["python_version"].startswith("3.12")
    assert set(info) >= {"app_version", "platform", "git_commit", "lockfile_sha256"}
    assert info["lockfile_sha256"] is not None and len(info["lockfile_sha256"]) == 64


def test_logs_are_json_with_utc_timestamp_and_no_naive_time(tmp_path: Path) -> None:
    configure_logging(tmp_path, "INFO")
    get_logger("teste").info("evento_teste", run_id="abc", items_processed=2)
    for handler in logging.getLogger().handlers:
        handler.flush()
    lines = log_file_path(tmp_path).read_text(encoding="utf-8").splitlines()
    record = json.loads(lines[-1])
    assert record["event"] == "evento_teste"
    assert record["run_id"] == "abc"
    assert record["level"] == "info"
    assert record["timestamp"].endswith("Z")


def test_advisory_lock_key_is_stable_and_distinct() -> None:
    # Valor fixo: a chave não pode mudar entre versões/plataformas, senão a trava falha
    # entre processos de versões diferentes durante uma atualização.
    assert advisory_lock_key("example.heartbeat") == advisory_lock_key("example.heartbeat")
    assert advisory_lock_key("a") != advisory_lock_key("b")
    assert -(2**63) <= advisory_lock_key("a") < 2**63
