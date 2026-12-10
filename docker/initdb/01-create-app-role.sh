#!/bin/sh
# Executado uma única vez, na criação do volume do banco.
# Cria o papel da aplicação (somente DML, sem DDL). As permissões nas tabelas são dadas
# pelas migrações (ALTER DEFAULT PRIVILEGES); tabelas imutáveis revogam UPDATE/DELETE.
set -eu

psql -v ON_ERROR_STOP=1 \
  --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v app_role="$SINAIS_APP_DB_ROLE" \
  -v app_password="$SINAIS_DB_APP_PASSWORD" \
  -v db_name="$POSTGRES_DB" <<'EOSQL'
CREATE ROLE :"app_role" LOGIN PASSWORD :'app_password' NOSUPERUSER NOCREATEDB NOCREATEROLE;
REVOKE ALL ON DATABASE :"db_name" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"db_name" TO :"app_role";
ALTER DATABASE :"db_name" SET timezone TO 'UTC';
EOSQL
