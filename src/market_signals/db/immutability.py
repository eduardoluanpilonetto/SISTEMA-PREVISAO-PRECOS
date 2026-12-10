"""Proteção de tabelas somente-inserção no nível do armazenamento (RNF-003).

Duas camadas, aplicadas por migração a cada tabela imutável:
1. o papel da aplicação recebe só SELECT e INSERT (os privilégios padrão do schema já não
   concedem UPDATE/DELETE; ver migração 0002) e `append_only_ddl` revoga de novo, por garantia;
2. gatilhos que recusam UPDATE, DELETE e TRUNCATE para qualquer papel, inclusive o dono
   (função `forbid_mutation()`, criada na migração 0001).

REGRA: toda tabela imutável (sinais, não emissões, erratas, apurações, transições de estado de
modelo, decisões sobre dados, versões de modelo, ...) DEVE ser adicionada a `IMMUTABLE_TABLES`
na mesma mudança que cria a tabela. O teste permanente
`tests/integration/test_immutability_registry.py` confere, para cada tabela registrada, que ela
existe, tem os gatilhos ativos e que o papel da aplicação não tem UPDATE/DELETE/TRUNCATE;
e falha se houver tabela com gatilho `forbid_mutation` fora do registro.
"""

import re

from sqlalchemy import Connection, text

_IDENTIFIER = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")

# Registro central. Vazio na US-001: as tabelas imutáveis chegam nas histórias de sinais,
# não emissões, apurações e registro de modelos.
IMMUTABLE_TABLES: frozenset[str] = frozenset()

FORBIDDEN_PRIVILEGES = ("UPDATE", "DELETE", "TRUNCATE")


def check_identifier(name: str) -> str:
    if not _IDENTIFIER.fullmatch(name):
        raise ValueError(f"Identificador SQL inválido: {name!r}")
    return name


def append_only_ddl(table: str, app_role: str) -> list[str]:
    """Comandos DDL que tornam `table` somente-inserção. Usar dentro de migrações."""
    table = check_identifier(table)
    app_role = check_identifier(app_role)
    return [
        f"REVOKE UPDATE, DELETE, TRUNCATE ON {table} FROM {app_role}",
        f"GRANT SELECT, INSERT ON {table} TO {app_role}",
        f"CREATE TRIGGER {table}_forbid_update_delete BEFORE UPDATE OR DELETE ON {table} "
        "FOR EACH ROW EXECUTE FUNCTION forbid_mutation()",
        f"CREATE TRIGGER {table}_forbid_truncate BEFORE TRUNCATE ON {table} "
        "FOR EACH STATEMENT EXECUTE FUNCTION forbid_mutation()",
    ]


def immutability_violations(conn: Connection, table: str, app_role: str) -> list[str]:
    """Lista o que falta para `table` estar protegida. Lista vazia = protegida."""
    table = check_identifier(table)
    app_role = check_identifier(app_role)
    exists = conn.execute(text("SELECT to_regclass(:t) IS NOT NULL"), {"t": f"public.{table}"})
    if not exists.scalar_one():
        return [f"{table}: tabela não existe"]

    problems: list[str] = []
    triggers = conn.execute(
        text(
            """
            SELECT t.tgtype, t.tgenabled
            FROM pg_trigger t
            JOIN pg_proc p ON p.oid = t.tgfoid
            WHERE t.tgrelid = to_regclass(:t) AND p.proname = 'forbid_mutation'
              AND NOT t.tgisinternal
            """
        ),
        {"t": f"public.{table}"},
    ).all()
    # Bits de tgtype: 1=ROW, 2=BEFORE, 8=DELETE, 16=UPDATE, 32=TRUNCATE.
    enabled = [int(tgtype) for tgtype, flag in triggers if flag != "D"]
    covers = {
        "UPDATE": any(t & 2 and t & 16 for t in enabled),
        "DELETE": any(t & 2 and t & 8 for t in enabled),
        "TRUNCATE": any(t & 2 and t & 32 for t in enabled),
    }
    problems += [
        f"{table}: sem gatilho ativo bloqueando {op}" for op, ok in covers.items() if not ok
    ]

    for privilege in FORBIDDEN_PRIVILEGES:
        has = conn.execute(
            text("SELECT has_table_privilege(:r, :t, :p)"),
            {"r": app_role, "t": f"public.{table}", "p": privilege},
        ).scalar_one()
        if has:
            problems.append(f"{table}: papel {app_role} tem {privilege}")
    return problems


def tables_with_forbid_mutation_trigger(conn: Connection) -> set[str]:
    rows = conn.execute(
        text(
            """
            SELECT DISTINCT c.relname
            FROM pg_trigger t
            JOIN pg_proc p ON p.oid = t.tgfoid
            JOIN pg_class c ON c.oid = t.tgrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE p.proname = 'forbid_mutation' AND n.nspname = 'public'
            """
        )
    ).scalars()
    return set(rows)
