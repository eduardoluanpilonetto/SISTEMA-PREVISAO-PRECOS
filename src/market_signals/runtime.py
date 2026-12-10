"""Ambiente registrado em cada execução (RNF-004: runtime e lockfile registrados)."""

import hashlib
import platform
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

from market_signals import __version__

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _lockfile_sha256(root: Path) -> str | None:
    lock = root / "uv.lock"
    if not lock.is_file():
        return None
    return hashlib.sha256(lock.read_bytes()).hexdigest()


def _git_commit(root: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],  # noqa: S607 - git resolvido pelo PATH
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    commit = result.stdout.strip()
    return commit if result.returncode == 0 and commit else None


@lru_cache(maxsize=1)
def runtime_info() -> dict[str, Any]:
    return {
        "app_version": __version__,
        "python_version": sys.version.split()[0],
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "git_commit": _git_commit(PROJECT_ROOT),
        "lockfile_sha256": _lockfile_sha256(PROJECT_ROOT),
    }
