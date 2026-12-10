"""Proteção de tabelas somente-inserção no nível do armazenamento (base para RNF-003).

Duas camadas, aplicadas por migração a cada tabela imutável (sinais, não emissões, erratas,
apurações, versões de modelo etc., em histórias futuras):
1. REVOKE UPDATE, DELETE, TRUNCATE do papel da aplicação;
2. gatilhos que recusam UPDATE, DELETE e TRUNCATE para qualquer papel, inclusive o dono
   (a função `forbid_mutation()` é criada na migração 0001).
"""

import re

_IDENTIFIER = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")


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
        f"CREATE TRIGGER {table}_forbid_update_delete BEFORE UPDATE OR DELETE ON {table} "
        "FOR EACH ROW EXECUTE FUNCTION forbid_mutation()",
        f"CREATE TRIGGER {table}_forbid_truncate BEFORE TRUNCATE ON {table} "
        "FOR EACH STATEMENT EXECUTE FUNCTION forbid_mutation()",
    ]
