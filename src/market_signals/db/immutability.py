"""Proteção de tabelas somente-inserção no nível do armazenamento (RNF-003).

Duas camadas, aplicadas por migração a cada tabela imutável:
1. o papel da aplicação recebe só SELECT e INSERT (os privilégios padrão do schema já não
   concedem UPDATE/DELETE; ver migração 0002) e `append_only_ddl` revoga de novo, por garantia;
2. gatilhos que recusam UPDATE, DELETE e TRUNCATE para qualquer papel, inclusive o dono
   (função `forbid_mutation()`, criada na migração 0001).

REGRA (classificação total, achado N1 da US-001): toda tabela do schema `public` (exceto
`alembic_version`) DEVE estar em `IMMUTABLE_TABLES` **ou** em `MUTABLE_TABLES` (com justificativa
escrita), na mesma mudança que cria a tabela. O teste permanente
`tests/integration/test_immutability_registry.py` falha se:
- houver tabela não classificada;
- uma tabela imutável não existir, não tiver gatilhos ativos e incondicionais para UPDATE, DELETE
  e TRUNCATE ou se o papel da aplicação tiver UPDATE/DELETE/TRUNCATE nela (inclusive UPDATE por
  coluna);
- uma tabela fora de `MUTABLE_TABLES` der UPDATE ou DELETE (inclusive por coluna) ao papel da
  aplicação;
- houver tabela com gatilho `forbid_mutation` fora de `IMMUTABLE_TABLES`.
"""

import re

from sqlalchemy import Connection, text

_IDENTIFIER = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")

# Registro central de tabelas somente-inserção.
IMMUTABLE_TABLES: frozenset[str] = frozenset(
    {
        "candle_versions",  # US-008: versões de candles ponto no tempo (RN-006)
        "candle_validations",  # US-008/US-010: decisões de validação sobre versões
    }
)

# Tabelas que o papel da aplicação pode alterar, cada uma com a justificativa.
MUTABLE_TABLES: dict[str, str] = {
    "job_runs": "Registro operacional: a linha nasce 'running' e recebe o fim da execução "
    "(UPDATE). DELETE e TRUNCATE revogados (RNF-013).",
}

UNCLASSIFIED_EXEMPT = frozenset({"alembic_version"})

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
            SELECT t.tgtype, t.tgenabled, t.tgqual IS NULL AS unconditional,
                   cardinality(t.tgattr::int2[]) = 0 AS all_columns
            FROM pg_trigger t
            JOIN pg_proc p ON p.oid = t.tgfoid
            WHERE t.tgrelid = to_regclass(:t) AND p.proname = 'forbid_mutation'
              AND NOT t.tgisinternal
            """
        ),
        {"t": f"public.{table}"},
    ).all()
    # Bits de tgtype: 1=ROW, 2=BEFORE, 8=DELETE, 16=UPDATE, 32=TRUNCATE.
    # Só contam gatilhos que disparam na operação normal (N2): habilitados em modo origem
    # ('O') ou sempre ('A'), sem cláusula WHEN e sem restrição `UPDATE OF coluna`.
    enabled = [
        int(tgtype)
        for tgtype, flag, unconditional, all_columns in triggers
        if flag in ("O", "A") and unconditional and all_columns
    ]
    covers = {
        "UPDATE": any(t & 2 and t & 16 for t in enabled),
        "DELETE": any(t & 2 and t & 8 for t in enabled),
        "TRUNCATE": any(t & 2 and t & 32 for t in enabled),
    }
    problems += [
        f"{table}: sem gatilho ativo bloqueando {op}" for op, ok in covers.items() if not ok
    ]

    problems += [
        f"{table}: papel {app_role} tem {privilege}"
        for privilege in app_role_mutation_privileges(conn, table, app_role, FORBIDDEN_PRIVILEGES)
    ]
    return problems


def app_role_mutation_privileges(
    conn: Connection, table: str, app_role: str, privileges: tuple[str, ...]
) -> list[str]:
    """Privilégios de alteração que o papel tem na tabela; UPDATE inclui o concedido por coluna."""
    found: list[str] = []
    for privilege in privileges:
        function = "has_any_column_privilege" if privilege == "UPDATE" else "has_table_privilege"
        has = conn.execute(
            text(f"SELECT {function}(:r, :t, :p)"),
            {"r": app_role, "t": f"public.{check_identifier(table)}", "p": privilege},
        ).scalar_one()
        if has:
            found.append(privilege)
    return found


def public_tables(conn: Connection) -> set[str]:
    rows = conn.execute(
        text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
    ).scalars()
    return set(rows)


def classification_violations(
    conn: Connection,
    app_role: str,
    *,
    immutable: frozenset[str] = IMMUTABLE_TABLES,
    mutable: dict[str, str] | None = None,
) -> list[str]:
    """Classificação total (N1): toda tabela é imutável ou mutável justificada, e só as
    mutáveis dão UPDATE/DELETE ao papel da aplicação. Lista vazia = conforme."""
    mutable = MUTABLE_TABLES if mutable is None else mutable
    problems: list[str] = []
    for table in sorted(immutable & set(mutable)):
        problems.append(f"{table}: classificada como imutável e mutável ao mesmo tempo")
    for table, reason in sorted(mutable.items()):
        if not reason.strip():
            problems.append(f"{table}: tabela mutável sem justificativa escrita")
    for table in sorted(public_tables(conn) - UNCLASSIFIED_EXEMPT):
        if table not in immutable and table not in mutable:
            problems.append(
                f"{table}: tabela não classificada (registre em IMMUTABLE_TABLES ou "
                "MUTABLE_TABLES com justificativa)"
            )
        if table not in mutable:
            problems += [
                f"{table}: papel {app_role} tem {privilege} fora de MUTABLE_TABLES"
                for privilege in app_role_mutation_privileges(
                    conn, table, app_role, ("UPDATE", "DELETE", "TRUNCATE")
                )
            ]
    for schema, table in tables_outside_public(conn):
        problems.append(
            f"{schema}.{table}: tabela fora do schema public (não coberta pela classificação)"
        )
    return problems


def tables_outside_public(conn: Connection) -> list[tuple[str, str]]:
    """Tabelas em schemas de usuário diferentes de `public` (a classificação só cobre `public`)."""
    rows = conn.execute(
        text(
            "SELECT schemaname, tablename FROM pg_tables WHERE schemaname NOT IN "
            "('public', 'pg_catalog', 'information_schema') AND schemaname NOT LIKE 'pg\\_%' "
            "ORDER BY 1, 2"
        )
    ).all()
    return [(r[0], r[1]) for r in rows]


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
