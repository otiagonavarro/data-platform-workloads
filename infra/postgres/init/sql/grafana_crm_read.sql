-- Leitura do outbox do CRM (dashboard "Gerador sintético e outbox"). Só a tabela crm.outbox.
GRANT CONNECT ON DATABASE crm TO grafana_reader;
GRANT USAGE ON SCHEMA crm TO grafana_reader;
GRANT SELECT ON crm.outbox TO grafana_reader;
-- consultas por janela de tempo do dashboard
CREATE INDEX IF NOT EXISTS ix_outbox_created_at ON crm.outbox (created_at);
