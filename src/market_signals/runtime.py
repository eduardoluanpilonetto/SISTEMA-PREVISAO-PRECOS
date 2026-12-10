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


def _git(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(  # noqa: S603 - argumentos fixos definidos no código
            ["git", *args],  # noqa: S607 - git resolvido pelo PATH
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def _git_commit(root: Path) -> str | None:
    out = _git(root, "rev-parse", "HEAD")
    return out.strip() or None if out is not None else None


def _git_dirty(root: Path) -> bool | None:
    """True se há alterações não commitadas em arquivos versionados, ou arquivos novos ainda não
    versionados em código, migrações ou configuração (achado N4). None: sem git."""
    tracked = _git(root, "status", "--porcelain", "--untracked-files=no")
    untracked = _git(
        root, "status", "--porcelain", "--untracked-files=all", "--", "src", "migrations", "config"
    )
    if tracked is None or untracked is None:
        return None
    return bool(tracked.strip()) or bool(untracked.strip())


@lru_cache(maxsize=1)
def runtime_info() -> dict[str, Any]:
    from market_signals.universe import config_sha256

    return {
        "app_version": __version__,
        "python_version": sys.version.split()[0],
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "git_commit": _git_commit(PROJECT_ROOT),
        # Corridas oficiais (sinais, backtest) deverão recusar árvore suja (histórias futuras).
        "git_dirty": _git_dirty(PROJECT_ROOT),
        "lockfile_sha256": _lockfile_sha256(PROJECT_ROOT),
        # Hash do catálogo de fontes + universo usados pela execução (RF-001, US-005).
        "universe_config_sha256": config_sha256(),
    }
