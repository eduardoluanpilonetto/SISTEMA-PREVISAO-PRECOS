"""Fixtures compartilhadas.

Banco para testes de integração (marcador `db`), em ordem de preferência:
1. `SINAIS_TEST_ADMIN_DATABASE_URL`: servidor PostgreSQL com papel que cria bancos e papéis
   (ex.: o contêiner do docker compose ou o serviço do CI);
2. PostgreSQL 16 embutido do pacote `pgserver` (dependência de desenvolvimento), sem Docker;
3. nenhum: os testes `db` são pulados com mensagem clara, exceto se
   `SINAIS_REQUIRE_DB_TESTS=1` (CI), quando a ausência de banco vira falha.
"""

import os
import secrets
import uuid
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.engine import make_url

from market_signals.db.engine import build_engine, normalize_url
from market_signals.db.migrate import upgrade_head

APP_ROLE = "sinais_app_test"
OWNER_ROLE = "sinais_owner_test"


def _db_unavailable(reason: str) -> None:
    message = f"Banco de teste indisponível: {reason}. Veja README, seção 'Testes'."
    if os.environ.get("SINAIS_REQUIRE_DB_TESTS") == "1":
        pytest.fail(message, pytrace=False)
    pytest.skip(message)


def _prepare_embedded_postgres(tmp_path_factory: pytest.TempPathFactory) -> None:
    """Prepara uma cópia dos binários do pgserver para uso nos testes. Dois contornos:

    1. o initdb do Windows falha se os binários estiverem em caminho não ASCII (o projeto
       fica em 'D:\\Protótipo IA'): o caminho entra em cp1252 num banco UTF-8 e o initdb
       aborta com "invalid byte sequence". A cópia fica no diretório temporário do pytest;
    2. o pacote não traz a base de fusos (share/postgresql/timezone), sem a qual nem
       'UTC' é aceito. Copiamos os arquivos TZif do pacote `tzdata` (mesmo formato).
    Afeta só os testes; o banco oficial é o contêiner postgres:16 (ADR-001).
    """
    import shutil
    from importlib.resources import files

    import pgserver._commands as commands
    import pgserver.postgres_server as server_module

    target_root = tmp_path_factory.mktemp("pginstall")
    if not str(target_root).isascii():
        _db_unavailable(
            "caminho temporário do pytest não é ASCII; use SINAIS_TEST_ADMIN_DATABASE_URL"
        )
    shutil.copytree(commands.POSTGRES_BIN_PATH.parent, target_root, dirs_exist_ok=True)
    tz_target = target_root / "share" / "postgresql" / "timezone"
    if not tz_target.exists():
        shutil.copytree(str(files("tzdata") / "zoneinfo"), tz_target)
    commands.POSTGRES_BIN_PATH = target_root / "bin"
    server_module.POSTGRES_BIN_PATH = target_root / "bin"  # type: ignore[attr-defined]


@pytest.fixture(scope="session")
def pg_admin_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    url = os.environ.get("SINAIS_TEST_ADMIN_DATABASE_URL")
    if url:
        yield url
        return
    try:
        import pgserver
    except ImportError:
        _db_unavailable("defina SINAIS_TEST_ADMIN_DATABASE_URL ou instale o grupo dev (pgserver)")
    try:
        _prepare_embedded_postgres(tmp_path_factory)
        server = pgserver.get_server(tmp_path_factory.mktemp("pgdata"), cleanup_mode="delete")
    except Exception as exc:  # pragma: no cover - depende do ambiente
        _db_unavailable(f"falha ao iniciar PostgreSQL embutido ({type(exc).__name__}: {exc})")
    try:
        yield server.get_uri()
    finally:
        server.cleanup()


@dataclass(frozen=True)
class DbHandle:
    owner_url: str
    app_url: str
    owner_engine: Engine
    app_engine: Engine
    app_role: str


def _admin_engine(admin_url: str) -> Engine:
    return build_engine(admin_url, pool_size=1).execution_options(isolation_level="AUTOCOMMIT")


def _ensure_role(admin: Engine, role: str, password: str, *, createdb: bool = False) -> None:
    with admin.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": role}
        ).scalar()
        verb = "ALTER" if exists else "CREATE"
        extra = " CREATEDB" if createdb else ""
        conn.execute(text(f"{verb} ROLE {role} LOGIN{extra} PASSWORD '{password}'"))


def create_test_database(admin_url: str, *, migrate: bool = True) -> DbHandle:
    admin = _admin_engine(admin_url)
    owner_password = secrets.token_hex(16)
    app_password = secrets.token_hex(16)
    db_name = f"sinais_test_{uuid.uuid4().hex[:12]}"
    try:
        _ensure_role(admin, OWNER_ROLE, owner_password)
        _ensure_role(admin, APP_ROLE, app_password)
        with admin.connect() as conn:
            conn.execute(text(f"CREATE DATABASE {db_name} OWNER {OWNER_ROLE}"))
            # Em PG15+ o schema public pertence a pg_database_owner (o dono do banco).
    finally:
        admin.dispose()

    base = make_url(normalize_url(admin_url))
    owner_url = base.set(username=OWNER_ROLE, password=owner_password, database=db_name)
    app_url = base.set(username=APP_ROLE, password=app_password, database=db_name)
    owner_s = owner_url.render_as_string(hide_password=False)
    app_s = app_url.render_as_string(hide_password=False)
    owner_engine = build_engine(owner_s)
    if migrate:
        upgrade_head(owner_engine, APP_ROLE)
    return DbHandle(owner_s, app_s, owner_engine, build_engine(app_s), APP_ROLE)


def drop_test_database(admin_url: str, db: DbHandle) -> None:
    db.owner_engine.dispose()
    db.app_engine.dispose()
    admin = _admin_engine(admin_url)
    name = make_url(db.owner_url).database
    try:
        with admin.connect() as conn:
            conn.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
    finally:
        admin.dispose()


@pytest.fixture(scope="session")
def migrated_db(pg_admin_url: str) -> Iterator[DbHandle]:
    db = create_test_database(pg_admin_url)
    try:
        yield db
    finally:
        drop_test_database(pg_admin_url, db)


@pytest.fixture
def fresh_db_factory(pg_admin_url: str) -> Iterator[object]:
    created: list[DbHandle] = []

    def factory(*, migrate: bool = True) -> DbHandle:
        db = create_test_database(pg_admin_url, migrate=migrate)
        created.append(db)
        return db

    yield factory
    for db in created:
        drop_test_database(pg_admin_url, db)


@pytest.fixture(autouse=True)
def _reset_logging() -> Iterator[None]:
    """Fecha os handlers de log ao fim de cada teste (no Windows, arquivo aberto não é apagado)."""
    yield
    import logging

    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()


def read_log_records(log_dir: object) -> list[dict[str, object]]:
    import json
    import logging
    from pathlib import Path

    for handler in logging.getLogger().handlers:
        handler.flush()
    records: list[dict[str, object]] = []
    for path in sorted(Path(str(log_dir)).glob("*.jsonl")):
        records += [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return records
