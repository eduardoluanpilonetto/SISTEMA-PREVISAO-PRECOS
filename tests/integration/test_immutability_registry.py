"""Teste PERMANENTE de imutabilidade (RNF-003, achado 2 da revisão da US-001).

Para cada tabela em `IMMUTABLE_TABLES`: a tabela existe no schema final das migrações, tem
gatilhos `forbid_mutation` ativos para UPDATE, DELETE e TRUNCATE e o papel da aplicação não
tem esses privilégios. E toda tabela com gatilho `forbid_mutation` precisa estar no registro.
Novas tabelas imutáveis entram no registro na mesma mudança que as cria.
"""

import pytest
from sqlalchemy import text

from market_signals.db.immutability import (
    IMMUTABLE_TABLES,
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
