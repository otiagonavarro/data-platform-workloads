#!/usr/bin/env bash
# Schema OLTP do CRM + permissões/publicação para o CDC do Airbyte.
set -euo pipefail
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname crm \
  -v crm_user="$CRM_DB_USER" -f /docker-entrypoint-initdb.d/sql/crm_schema.sql
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname crm \
  -v crm_user="$CRM_DB_USER" -v airbyte_user="$AIRBYTE_DB_USER" -f /docker-entrypoint-initdb.d/sql/airbyte_cdc.sql
psql --username "$POSTGRES_USER" --dbname crm -c "CREATE EXTENSION IF NOT EXISTS pg_stat_statements"
