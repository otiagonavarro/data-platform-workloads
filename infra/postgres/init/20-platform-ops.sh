#!/usr/bin/env bash
# Banco operacional da plataforma (auditoria do dag-dispatcher) + leitor do Grafana.
# Idempotente: também é aplicado em instâncias existentes por `make platform-ops-migrate`.
set -euo pipefail
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres \
  -v disp_pw="${DAG_DISPATCHER_DB_PASSWORD:-dag_dispatcher}" -v graf_pw="${GRAFANA_DB_PASSWORD:-grafana}" \
  -f /docker-entrypoint-initdb.d/sql/platform_ops_roles.sql
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname platform_ops -f /docker-entrypoint-initdb.d/sql/platform_ops.sql
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname airflow -f /docker-entrypoint-initdb.d/sql/grafana_airflow_read.sql
