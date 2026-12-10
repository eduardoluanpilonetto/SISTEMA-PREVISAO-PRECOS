#!/bin/sh
# Executado uma única vez, na criação do volume do banco (arquivo executável: o entrypoint o
# roda em processo próprio, sem "source").
# Cria o papel da aplicação (somente DML, sem DDL). As permissões nas tabelas são dadas
# pelas migrações; tabelas imutáveis só têm SELECT/INSERT (ADR-001).
# A senha é lida do ambiente pelo próprio psql (\getenv), sem aparecer na linha de comando.
set -eu

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'EOSQL'
\getenv app_role SINAIS_APP_DB_ROLE
\getenv app_password SINAIS_DB_APP_PASSWORD
\getenv db_name POSTGRES_DB
CREATE ROLE :"app_role" LOGIN PASSWORD :'app_password' NOSUPERUSER NOCREATEDB NOCREATEROLE;
REVOKE ALL ON DATABASE :"db_name" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"db_name" TO :"app_role";
ALTER DATABASE :"db_name" SET timezone TO 'UTC';
EOSQL
