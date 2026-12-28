-- Auditoria do dag-dispatcher (banco platform_ops). Um registro por invocação da função.
CREATE SCHEMA IF NOT EXISTS dispatch AUTHORIZATION dag_dispatcher;

CREATE TABLE IF NOT EXISTS dispatch.events (
    id              bigserial PRIMARY KEY,
    request_id      text,                     -- aws_request_id da invocação
    received_at     timestamptz NOT NULL DEFAULT now(),
    event           text,
    correlation_id  text,
    source_dag_id   text,
    source_run_id   text,
    source_task_id  text,
    payload         jsonb,
    status          text NOT NULL CHECK (status IN ('dispatched', 'no_route', 'error')),
    triggered       jsonb,                    -- [{dag_id, dag_run_id, created}]
    error           text,
    duration_ms     integer
);
ALTER TABLE dispatch.events OWNER TO dag_dispatcher;
CREATE INDEX IF NOT EXISTS ix_events_received_at ON dispatch.events (received_at);
CREATE INDEX IF NOT EXISTS ix_events_correlation_id ON dispatch.events (correlation_id);
CREATE INDEX IF NOT EXISTS ix_events_event ON dispatch.events (event, received_at);
COMMENT ON TABLE dispatch.events IS 'Eventos de pipeline processados pelo dag-dispatcher (services/dag-dispatcher)';

GRANT CONNECT ON DATABASE platform_ops TO grafana_reader;
GRANT USAGE ON SCHEMA dispatch TO grafana_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA dispatch TO grafana_reader;
ALTER DEFAULT PRIVILEGES FOR ROLE dag_dispatcher IN SCHEMA dispatch GRANT SELECT ON TABLES TO grafana_reader;
