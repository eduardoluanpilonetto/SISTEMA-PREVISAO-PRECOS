"""Teste PERMANENTE de imutabilidade (RNF-003, achado 2 da revisão da US-001).

Para cada tabela em `IMMUTABLE_TABLES`: a tabela existe no schema final das migrações, tem
gatilhos `forbid_mutation` ativos para UPDATE, DELETE e TRUNCATE e o papel da aplicação não
tem esses privilégios. E toda tabela com gatilho `forbid_mutation` precisa estar no registro.
Novas tabelas imutáveis entram no registro na mesma mudança que as cria.

US-091 (achado N1): classificação total — toda tabela é imutável ou mutável justificada, e só as
mutáveis dão UPDATE/DELETE (inclusive por coluna) ao papel da aplicação. Achado N2: gatilhos
que não disparam na operação normal não contam como proteção.
"""

from collections.abc import Iterator

import pytest
from sqlalchemy import Connection, text

from market_signals.db.immutability import (
    IMMUTABLE_TABLES,
    MUTABLE_TABLES,
    append_only_ddl,
    classification_violations,
    immutability_violations,
    tables_with_forbid_mutation_trigger,
)
from tests.conftest import DbHandle

pytestmark = pytest.mark.db


@pytest.fixture(scope="module")
def head_db(pg_admin_url: str):  # type: ignore[no-untyped-def]
    """Banco só com as migrações (sem tabelas criadas por outros testes)."""
    from tests.conftest import create_test_database, drop_test_database

    db = create_test_database(pg_admin_url)
    yield db
    drop_test_database(pg_admin_url, db)


def test_every_registered_immutable_table_is_protected(head_db: DbHandle) -> None:
    with head_db.owner_engine.connect() as conn:
        violations = [
            problem
            for table in sorted(IMMUTABLE_TABLES)
            for problem in immutability_violations(conn, table, head_db.app_role)
        ]
    assert violations == []


def test_every_table_with_immutability_trigger_is_registered(head_db: DbHandle) -> None:
    with head_db.owner_engine.connect() as conn:
        assert tables_with_forbid_mutation_trigger(conn) <= IMMUTABLE_TABLES


def test_new_tables_do_not_grant_update_or_delete_by_default(head_db: DbHandle) -> None:
    """Privilégios padrão fechados: tabela nova dá ao papel da aplicação só SELECT e INSERT."""
    with head_db.owner_engine.begin() as conn:
        conn.execute(text("CREATE TABLE default_privs_probe (id int)"))
        privileges = {
            p: conn.execute(
                text("SELECT has_table_privilege(:r, 'default_privs_probe', :p)"),
                {"r": head_db.app_role, "p": p},
            ).scalar_one()
            for p in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE")
        }
        conn.execute(text("DROP TABLE default_privs_probe"))
    assert privileges == {
        "SELECT": True,
        "INSERT": True,
        "UPDATE": False,
        "DELETE": False,
        "TRUNCATE": False,
    }


def test_every_table_is_classified_and_only_mutable_tables_allow_update(
    head_db: DbHandle,
) -> None:
    with head_db.owner_engine.connect() as conn:
        assert classification_violations(conn, head_db.app_role) == []


def test_mutable_tables_have_written_justification() -> None:
    assert MUTABLE_TABLES, "job_runs deve estar classificada como mutável"
    assert all(reason.strip() for reason in MUTABLE_TABLES.values())
    assert not (IMMUTABLE_TABLES & set(MUTABLE_TABLES))


@pytest.fixture
def scratch(head_db: DbHandle) -> Iterator[Connection]:
    """Conexão do dono numa transação desfeita no fim (DDL é transacional no PostgreSQL)."""
    with head_db.owner_engine.connect() as conn:
        trans = conn.begin()
        try:
            yield conn
        finally:
            trans.rollback()


def test_negative_control_unclassified_table_fails(head_db: DbHandle, scratch: Connection) -> None:
    scratch.execute(text("CREATE TABLE forgotten_signals (id int)"))
    problems = classification_violations(scratch, head_db.app_role)
    assert any("forgotten_signals: tabela não classificada" in p for p in problems)


def test_negative_control_table_level_update_outside_mutable_fails(
    head_db: DbHandle, scratch: Connection
) -> None:
    scratch.execute(text("CREATE TABLE probe_upd (id int, status text)"))
    scratch.execute(text(f"GRANT UPDATE ON probe_upd TO {head_db.app_role}"))
    problems = classification_violations(
        scratch, head_db.app_role, immutable=IMMUTABLE_TABLES | {"probe_upd"}
    )
    assert "probe_upd: papel sinais_app_test tem UPDATE fora de MUTABLE_TABLES" in problems


def test_negative_control_column_level_update_outside_mutable_fails(
    head_db: DbHandle, scratch: Connection
) -> None:
    scratch.execute(text("CREATE TABLE probe_col (id int, status text)"))
    scratch.execute(text(f"GRANT UPDATE (status) ON probe_col TO {head_db.app_role}"))
    problems = classification_violations(
        scratch, head_db.app_role, immutable=IMMUTABLE_TABLES | {"probe_col"}
    )
    assert "probe_col: papel sinais_app_test tem UPDATE fora de MUTABLE_TABLES" in problems


def test_negative_control_delete_outside_mutable_fails(
    head_db: DbHandle, scratch: Connection
) -> None:
    scratch.execute(text("CREATE TABLE probe_del (id int)"))
    scratch.execute(text(f"GRANT DELETE ON probe_del TO {head_db.app_role}"))
    problems = classification_violations(
        scratch, head_db.app_role, immutable=IMMUTABLE_TABLES | {"probe_del"}
    )
    assert "probe_del: papel sinais_app_test tem DELETE fora de MUTABLE_TABLES" in problems


def test_negative_control_truncate_outside_mutable_fails(
    head_db: DbHandle, scratch: Connection
) -> None:
    """Achado 9 (M1A): TRUNCATE também é privilégio de alteração."""
    scratch.execute(text("CREATE TABLE probe_trunc (id int)"))
    scratch.execute(text(f"GRANT TRUNCATE ON probe_trunc TO {head_db.app_role}"))
    problems = classification_violations(
        scratch, head_db.app_role, immutable=IMMUTABLE_TABLES | {"probe_trunc"}
    )
    assert "probe_trunc: papel sinais_app_test tem TRUNCATE fora de MUTABLE_TABLES" in problems


def test_negative_control_table_outside_public_schema_fails(
    head_db: DbHandle, scratch: Connection
) -> None:
    """Achado 9 (M1A): tabela em outro schema escaparia da classificação."""
    scratch.execute(text("CREATE SCHEMA probe_schema"))
    scratch.execute(text("CREATE TABLE probe_schema.hidden (id int)"))
    problems = classification_violations(scratch, head_db.app_role)
    assert any(p.startswith("probe_schema.hidden: tabela fora do schema public") for p in problems)


def test_negative_control_mutable_table_without_reason_fails(
    head_db: DbHandle, scratch: Connection
) -> None:
    problems = classification_violations(scratch, head_db.app_role, mutable={"job_runs": "  "})
    assert "job_runs: tabela mutável sem justificativa escrita" in problems


def _protected_probe(conn: Connection, app_role: str, table: str) -> None:
    conn.execute(text(f"CREATE TABLE {table} (id int, status text)"))
    for ddl in append_only_ddl(table, app_role):
        conn.execute(text(ddl))


def test_protected_probe_has_no_violation(head_db: DbHandle, scratch: Connection) -> None:
    _protected_probe(scratch, head_db.app_role, "probe_ok")
    assert immutability_violations(scratch, "probe_ok", head_db.app_role) == []


@pytest.mark.parametrize(
    ("label", "sabotage", "expected"),
    [
        (
            "replica-only",
            "ALTER TABLE {t} ENABLE REPLICA TRIGGER {t}_forbid_update_delete",
            "sem gatilho ativo bloqueando UPDATE",
        ),
        (
            "column-update",
            "GRANT UPDATE (status) ON {t} TO {role}",
            "tem UPDATE",
        ),
    ],
)
def test_negative_control_n2_triggers_and_column_grants(
    head_db: DbHandle, scratch: Connection, label: str, sabotage: str, expected: str
) -> None:
    table = f"probe_{label.replace('-', '_')}"
    _protected_probe(scratch, head_db.app_role, table)
    scratch.execute(text(sabotage.format(t=table, role=head_db.app_role)))
    problems = immutability_violations(scratch, table, head_db.app_role)
    assert any(expected in p for p in problems), problems


@pytest.mark.parametrize(
    "trigger_ddl",
    [
        "CREATE TRIGGER {t}_cond BEFORE UPDATE OR DELETE ON {t} FOR EACH ROW "
        "WHEN (OLD.id < 0) EXECUTE FUNCTION forbid_mutation()",
        "CREATE TRIGGER {t}_col BEFORE UPDATE OF status OR DELETE ON {t} FOR EACH ROW "
        "EXECUTE FUNCTION forbid_mutation()",
    ],
    ids=["when-clause", "update-of-column"],
)
def test_negative_control_n2_conditional_triggers_do_not_count(
    head_db: DbHandle, scratch: Connection, trigger_ddl: str
) -> None:
    table = "probe_cond"
    scratch.execute(text(f"CREATE TABLE {table} (id int, status text)"))
    scratch.execute(text(trigger_ddl.format(t=table)))
    scratch.execute(
        text(
            f"CREATE TRIGGER {table}_trunc BEFORE TRUNCATE ON {table} "
            "FOR EACH STATEMENT EXECUTE FUNCTION forbid_mutation()"
        )
    )
    problems = immutability_violations(scratch, table, head_db.app_role)
    assert f"{table}: sem gatilho ativo bloqueando UPDATE" in problems
