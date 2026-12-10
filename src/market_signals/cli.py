"""Linha de comando: `market-signals db upgrade`, `jobs run <nome>`, `web` (interface)."""

import argparse
import sys
from collections.abc import Sequence

from sqlalchemy.exc import DBAPIError, OperationalError

from market_signals.config import ConfigurationError, get_settings, require_secret
from market_signals.db.engine import build_engine
from market_signals.db.migrate import upgrade_head
from market_signals.jobs.lock import PostgresAdvisoryLock
from market_signals.jobs.registry import JOBS, UnknownJobError, get_job
from market_signals.jobs.repository import SqlJobRunRepository
from market_signals.jobs.runner import JobRunner, JobStatus
from market_signals.logging_setup import configure_logging, get_logger

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2


class UsageError(ValueError):
    """Erro de uso da linha de comando (parâmetro malformado)."""


def _parse_params(raw: Sequence[str]) -> dict[str, str]:
    params: dict[str, str] = {}
    for item in raw:
        key, sep, value = item.partition("=")
        if not sep or not key:
            raise UsageError(f"Parâmetro inválido '{item}'; use chave=valor.")
        params[key] = value
    return params


def _cmd_db_upgrade() -> int:
    settings = get_settings()
    url = require_secret(settings.migrations_database_url, "SINAIS_MIGRATIONS_DATABASE_URL")
    engine = build_engine(url, pool_size=1)
    try:
        upgrade_head(engine, settings.app_db_role)
    finally:
        engine.dispose()
    get_logger("market_signals.cli").info("db_upgraded")
    return EXIT_OK


def _cmd_jobs_run(name: str, raw_params: Sequence[str]) -> int:
    job = get_job(name)
    params = _parse_params(raw_params)
    url = require_secret(get_settings().database_url, "SINAIS_DATABASE_URL")
    engine = build_engine(url)
    try:
        runner = JobRunner(PostgresAdvisoryLock(engine), SqlJobRunRepository(engine), engine=engine)
        outcome = runner.run(name, job, params)
    finally:
        engine.dispose()
    if outcome.status is JobStatus.FAILED or not outcome.persisted:
        return EXIT_FAILED
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="market-signals")
    sub = parser.add_subparsers(dest="group", required=True)

    db = sub.add_parser("db", help="Banco de dados").add_subparsers(dest="action", required=True)
    db.add_parser("upgrade", help="Aplica as migrações pendentes")

    jobs = sub.add_parser("jobs", help="Jobs").add_subparsers(dest="action", required=True)
    jobs.add_parser("list", help="Lista os jobs cadastrados")
    run = jobs.add_parser("run", help="Executa um job com trava e registro")
    run.add_argument("name")
    run.add_argument("--param", action="append", default=[], metavar="CHAVE=VALOR")

    sub.add_parser("web", help="Sobe a interface web local (padrão http://127.0.0.1:8000)")
    return parser


def _cmd_web() -> int:  # pragma: no cover - sobe o servidor; coberto por build_app nos testes
    from market_signals.web.server import serve

    settings = get_settings()
    print(f"Interface em http://{settings.web_host}:{settings.web_port}  (Ctrl+C para sair)")
    serve(settings)
    return EXIT_OK


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = get_settings()
    configure_logging(settings.log_dir, settings.log_level)
    log = get_logger("market_signals.cli")
    try:
        if args.group == "db":
            return _cmd_db_upgrade()
        if args.group == "web":
            return _cmd_web()
        if args.action == "list":
            for name in sorted(JOBS):
                print(name)
            return EXIT_OK
        return _cmd_jobs_run(args.name, args.param)
    except (ConfigurationError, UnknownJobError, UsageError) as exc:
        log.error("cli_usage_error", error_type=type(exc).__name__, message=str(exc))
        return EXIT_USAGE
    except OperationalError as exc:
        # Mensagem própria, sem o texto do driver (que pode conter host/usuário).
        log.error(
            "database_unavailable",
            error_type=type(exc.orig).__name__,
            message="Banco de dados inacessível. O PostgreSQL está no ar? (README, Instalação)",
        )
        return EXIT_FAILED
    except DBAPIError as exc:
        log.error(
            "database_error",
            error_type=type(exc.orig).__name__,
            message="Erro no banco de dados. As migrações foram aplicadas? "
            "(market-signals db upgrade)",
        )
        return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
