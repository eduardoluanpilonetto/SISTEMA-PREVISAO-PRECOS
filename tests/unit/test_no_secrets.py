"""Varredura de segredos no repositório (RNF-011), também executada no pre-commit e no CI."""

import subprocess
from pathlib import Path

from detect_secrets import SecretsCollection
from detect_secrets.settings import default_settings

from market_signals.runtime import PROJECT_ROOT

EXCLUDED = {"uv.lock"}


def _scan(paths: list[Path]) -> dict[str, list[str]]:
    collection = SecretsCollection()
    with default_settings():
        for path in paths:
            collection.scan_file(str(path))
    return {
        filename: sorted({secret.type for secret in secrets})
        for filename, secrets in collection.data.items()
        if secrets
    }


def _tracked_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],  # noqa: S607
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return [PROJECT_ROOT / f for f in result.stdout.splitlines() if f and f not in EXCLUDED]


def test_repository_has_no_secrets() -> None:
    files = [p for p in _tracked_files() if p.is_file()]
    assert len(files) > 10
    assert _scan(files) == {}


def test_scanner_detects_a_planted_secret(tmp_path: Path) -> None:
    """Controle negativo: garante que a varredura não está 'cega'."""
    planted = tmp_path / "config.py"
    key = "AKIA" + "ZXCVBNMASDFGHJKL"  # montado em partes para não disparar no próprio arquivo
    planted.write_text(f'aws_access_key_id = "{key}"\n', encoding="utf-8")
    assert _scan([planted]) != {}
