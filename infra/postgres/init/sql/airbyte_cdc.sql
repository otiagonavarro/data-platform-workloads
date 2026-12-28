-- Pré-requisitos do CDC (Airbyte source-postgres, método CDC / pgoutput).
-- O replication slot NÃO é criado aqui: um slot sem consumidor retém WAL.
-- Ele é criado por `make airbyte-setup` (ingestion/airbyte/sql/create_replication_slot.sql).

GRANT CONNECT ON DATABASE crm TO :"airbyte_user";
GRANT USAGE ON SCHEMA crm TO :"airbyte_user";
GRANT SELECT ON ALL TABLES IN SCHEMA crm TO :"airbyte_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"crm_user" IN SCHEMA crm GRANT SELECT ON TABLES TO :"airbyte_user";

-- Publicação apenas com as tabelas de negócio (o outbox fica de fora)
DROP PUBLICATION IF EXISTS airbyte_crm_pub;
CREATE PUBLICATION airbyte_crm_pub FOR TABLE
    crm.teams,
    crm.users,
    crm.accounts,
    crm.contacts,
    crm.products,
    crm.campaigns,
    crm.leads,
    crm.campaign_members,
    crm.opportunities,
    crm.opportunity_line_items,
    crm.orders,
    crm.activities,
    crm.cases;
