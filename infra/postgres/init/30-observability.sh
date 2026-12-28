#!/usr/bin/env bash
# Observabilidade: role do postgres-exporter (pg_monitor) e leitura do CRM (outbox) pelo Grafana.
# Idempotente: também é aplicado em instâncias existentes por `make platform-ops-migrate`.
set -euo pipefail
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
  -v exp_pw="${POSTGRES_EXPORTER_DB_PASSWORD:-postgres_exporter}" \
  -f /docker-entrypoint-initdb.d/sql/observability_roles.sql
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname crm -f /docker-entrypoint-initdb.d/sql/grafana_crm_read.sql
