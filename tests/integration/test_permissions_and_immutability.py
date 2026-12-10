"""Permissões do papel da aplicação e base de imutabilidade (RNF-003)."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from market_signals.db.immutability import append_only_ddl, immutability_violations
from tests.conftest import DbHandle

pytestmark = pytest.mark.db


def test_app_role_cannot_create_tables(migrated_db: DbHandle) -> None:
    with pytest.raises(DBAPIError, match="permission denied"):
        with migrated_db.app_engine.begin() as conn:
            conn.execute(text("CREATE TABLE intrusa (id int)"))


def test_app_role_cannot_delete_job_history(migrated_db: DbHandle) -> None:
    for statement in ("DELETE FROM job_runs", "TRUNCATE job_runs"):
        with pytest.raises(DBAPIError, match="permission denied"):
            with migrated_db.app_engine.begin() as conn:
                conn.execute(text(statement))


def test_app_role_cannot_touch_alembic_version(migrated_db: DbHandle) -> None:
    with pytest.raises(DBAPIError, match="permission denied"):
        with migrated_db.app_engine.begin() as conn:
            conn.execute(text("UPDATE alembic_version SET version_num = 'x'"))


@pytest.fixture(scope="module")
def append_only_table(migrated_db: DbHandle) -> DbHandle:
    with migrated_db.owner_engine.begin() as conn:
        conn.execute(text("CREATE TABLE ledger (id int PRIMARY KEY, payload text NOT NULL)"))
        for statement in append_only_ddl("ledger", migrated_db.app_role):
            conn.execute(text(statement))
    return migrated_db


def test_append_only_table_accepts_insert_and_select(append_only_table: DbHandle) -> None:
    with append_only_table.app_engine.begin() as conn:
        conn.execute(text("INSERT INTO ledger VALUES (1, 'a')"))
        assert conn.execute(text("SELECT payload FROM ledger WHERE id = 1")).scalar_one() == "a"


@pytest.mark.parametrize(
    "statement",
    ["UPDATE ledger SET payload = 'b'", "DELETE FROM ledger", "TRUNCATE ledger"],
)
def test_append_only_table_refuses_mutation_by_app_role(
    append_only_table: DbHandle, statement: str
) -> None:
    with pytest.raises(DBAPIError, match="permission denied"):
        with append_only_table.app_engine.begin() as conn:
            conn.execute(text(statement))


@pytest.mark.parametrize(
    "statement",
    ["UPDATE ledger SET payload = 'b'", "DELETE FROM ledger", "TRUNCATE ledger"],
)
def test_append_only_table_refuses_mutation_even_by_owner(
    append_only_table: DbHandle, statement: str
) -> None:
    with append_only_table.owner_engine.begin() as conn:
        conn.execute(text("INSERT INTO ledger VALUES (2, 'x') ON CONFLICT DO NOTHING"))
    with pytest.raises(DBAPIError, match="imutável"):
        with append_only_table.owner_engine.begin() as conn:
            conn.execute(text(statement))


def test_violation_checker_accepts_protected_table(append_only_table: DbHandle) -> None:
    with append_only_table.owner_engine.connect() as conn:
        assert immutability_violations(conn, "ledger", append_only_table.app_role) == []


def test_violation_checker_flags_unprotected_and_missing_tables(migrated_db: DbHandle) -> None:
    """Controle negativo do teste permanente: tabela 'marcada' sem proteção é acusada."""
    with migrated_db.owner_engine.begin() as conn:
        conn.execute(text("CREATE TABLE unprotected (id int)"))
        conn.execute(text(f"GRANT UPDATE, DELETE ON unprotected TO {migrated_db.app_role}"))
        problems = immutability_violations(conn, "unprotected", migrated_db.app_role)
        missing = immutability_violations(conn, "nao_existe", migrated_db.app_role)
        conn.execute(text("DROP TABLE unprotected"))
    assert any("UPDATE" in p and "gatilho" in p for p in problems)
    assert any("TRUNCATE" in p for p in problems)
    assert any("tem UPDATE" in p for p in problems)
    assert any("tem DELETE" in p for p in problems)
    assert missing == ["nao_existe: tabela não existe"]


def test_disabled_trigger_is_flagged(migrated_db: DbHandle) -> None:
    with migrated_db.owner_engine.begin() as conn:
        conn.execute(text("CREATE TABLE ledger_off (id int)"))
        for statement in append_only_ddl("ledger_off", migrated_db.app_role):
            conn.execute(text(statement))
        conn.execute(text("ALTER TABLE ledger_off DISABLE TRIGGER ledger_off_forbid_truncate"))
        problems = immutability_violations(conn, "ledger_off", migrated_db.app_role)
        conn.execute(text("DROP TABLE ledger_off"))
    assert problems == ["ledger_off: sem gatilho ativo bloqueando TRUNCATE"]
