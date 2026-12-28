#!/usr/bin/env bash
# Cria roles e bancos de cada workload na instância compartilhada.
set -euo pipefail

create_db() {
  local db="$1" role="$2" password="$3"
  psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
    -v db="$db" -v role="$role" -v pw="$password" <<-'EOSQL'
	SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', :'role', :'pw')
	WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'role') \gexec
	SELECT format('CREATE DATABASE %I OWNER %I', :'db', :'role')
	WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'db') \gexec
EOSQL
}

create_db crm             "$CRM_DB_USER"  "$CRM_DB_PASSWORD"
create_db airflow         airflow         "$AIRFLOW_DB_PASSWORD"
create_db lakekeeper      lakekeeper      "$LAKEKEEPER_DB_PASSWORD"
create_db openmetadata_db openmetadata    "$OPENMETADATA_DB_PASSWORD"

# Role de replicação usada pelo Airbyte (CDC via pgoutput)
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
  -v role="$AIRBYTE_DB_USER" -v pw="$AIRBYTE_DB_PASSWORD" <<-'EOSQL'
	SELECT format('CREATE ROLE %I LOGIN REPLICATION PASSWORD %L', :'role', :'pw')
	WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'role') \gexec
EOSQL
