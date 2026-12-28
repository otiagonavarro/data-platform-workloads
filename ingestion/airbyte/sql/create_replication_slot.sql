-- Executado por `make airbyte-setup` imediatamente antes de criar a conexão.
SELECT pg_create_logical_replication_slot('airbyte_crm_slot', 'pgoutput')
WHERE NOT EXISTS (SELECT 1 FROM pg_replication_slots WHERE slot_name = 'airbyte_crm_slot');
