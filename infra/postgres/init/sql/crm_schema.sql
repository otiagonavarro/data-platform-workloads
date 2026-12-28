-- CRM OLTP schema (GENERATED from the entity spec - docs/crm-domain-model.md)
-- Executed by infra/postgres/init/10-crm-schema.sh as the CRM application role.

CREATE SCHEMA IF NOT EXISTS crm AUTHORIZATION :"crm_user";
SET ROLE :"crm_user";
SET search_path TO crm;

-- domain: organization
CREATE TABLE IF NOT EXISTS crm.teams (
    team_id                    uuid PRIMARY KEY,
    name                       text NOT NULL,
    function                   text NOT NULL CHECK (function IN ('sales', 'customer_success', 'support', 'marketing')),
    region                     text NOT NULL CHECK (region IN ('south', 'southeast', 'northeast', 'midwest', 'north')),
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.teams IS 'Times comerciais / de atendimento (domain: organization)';
CREATE INDEX IF NOT EXISTS ix_teams_updated_at ON crm.teams (updated_at);

-- domain: organization
CREATE TABLE IF NOT EXISTS crm.users (
    user_id                    uuid PRIMARY KEY,
    team_id                    uuid NOT NULL,
    full_name                  text NOT NULL,
    email                      text NOT NULL,
    role                       text NOT NULL CHECK (role IN ('sdr', 'account_executive', 'account_manager', 'support_agent', 'marketing_manager', 'sales_manager')),
    is_active                  boolean NOT NULL,
    hired_at                   date NOT NULL,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.users IS 'Usuários internos do CRM (vendedores, agentes, marketing) (domain: organization)';
CREATE INDEX IF NOT EXISTS ix_users_updated_at ON crm.users (updated_at);
CREATE INDEX IF NOT EXISTS ix_users_team_id ON crm.users (team_id);

-- domain: customer
CREATE TABLE IF NOT EXISTS crm.accounts (
    account_id                 uuid PRIMARY KEY,
    name                       text NOT NULL,
    tax_id                     text NOT NULL,
    industry                   text NOT NULL CHECK (industry IN ('technology', 'retail', 'finance', 'healthcare', 'manufacturing', 'education', 'logistics', 'agribusiness', 'services')),
    segment                    text NOT NULL CHECK (segment IN ('smb', 'mid_market', 'enterprise')),
    employee_count             integer NOT NULL,
    annual_revenue             numeric(18,2) NOT NULL,
    website                    text,
    billing_city               text NOT NULL,
    billing_state              text NOT NULL,
    billing_country            text NOT NULL,
    owner_id                   uuid NOT NULL,
    status                     text NOT NULL CHECK (status IN ('prospect', 'customer', 'churned')),
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.accounts IS 'Empresas clientes e prospects (domain: customer)';
CREATE INDEX IF NOT EXISTS ix_accounts_updated_at ON crm.accounts (updated_at);
CREATE INDEX IF NOT EXISTS ix_accounts_owner_id ON crm.accounts (owner_id);

-- domain: customer
CREATE TABLE IF NOT EXISTS crm.contacts (
    contact_id                 uuid PRIMARY KEY,
    account_id                 uuid NOT NULL,
    first_name                 text NOT NULL,
    last_name                  text NOT NULL,
    email                      text NOT NULL,
    phone                      text,
    job_title                  text NOT NULL,
    is_primary                 boolean NOT NULL,
    owner_id                   uuid NOT NULL,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.contacts IS 'Pessoas de contato nas contas (domain: customer)';
CREATE INDEX IF NOT EXISTS ix_contacts_updated_at ON crm.contacts (updated_at);
CREATE INDEX IF NOT EXISTS ix_contacts_account_id ON crm.contacts (account_id);
CREATE INDEX IF NOT EXISTS ix_contacts_owner_id ON crm.contacts (owner_id);

-- domain: product
CREATE TABLE IF NOT EXISTS crm.products (
    product_id                 uuid PRIMARY KEY,
    sku                        text NOT NULL,
    name                       text NOT NULL,
    family                     text NOT NULL CHECK (family IN ('platform', 'add_on', 'services', 'support')),
    unit_price                 numeric(18,2) NOT NULL,
    currency                   text NOT NULL,
    billing_period             text NOT NULL CHECK (billing_period IN ('one_time', 'monthly', 'annual')),
    is_active                  boolean NOT NULL,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.products IS 'Catálogo de produtos e serviços (domain: product)';
CREATE INDEX IF NOT EXISTS ix_products_updated_at ON crm.products (updated_at);

-- domain: marketing
CREATE TABLE IF NOT EXISTS crm.campaigns (
    campaign_id                uuid PRIMARY KEY,
    name                       text NOT NULL,
    channel                    text NOT NULL CHECK (channel IN ('email', 'paid_search', 'social', 'event', 'webinar', 'content', 'partner')),
    status                     text NOT NULL CHECK (status IN ('planned', 'active', 'completed', 'aborted')),
    budget                     numeric(18,2) NOT NULL,
    actual_cost                numeric(18,2) NOT NULL,
    start_date                 date NOT NULL,
    end_date                   date NOT NULL,
    owner_id                   uuid NOT NULL,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.campaigns IS 'Campanhas de marketing (domain: marketing)';
CREATE INDEX IF NOT EXISTS ix_campaigns_updated_at ON crm.campaigns (updated_at);
CREATE INDEX IF NOT EXISTS ix_campaigns_owner_id ON crm.campaigns (owner_id);

-- domain: sales
CREATE TABLE IF NOT EXISTS crm.leads (
    lead_id                    uuid PRIMARY KEY,
    first_name                 text NOT NULL,
    last_name                  text NOT NULL,
    email                      text NOT NULL,
    phone                      text,
    company_name               text NOT NULL,
    job_title                  text,
    source                     text NOT NULL CHECK (source IN ('website', 'campaign', 'referral', 'event', 'outbound', 'partner')),
    status                     text NOT NULL CHECK (status IN ('new', 'contacted', 'qualified', 'disqualified', 'converted')),
    score                      integer NOT NULL,
    campaign_id                uuid,
    owner_id                   uuid NOT NULL,
    converted_account_id       uuid,
    converted_contact_id       uuid,
    converted_opportunity_id   uuid,
    converted_at               timestamptz,
    disqualified_reason        text,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.leads IS 'Leads (potenciais clientes ainda não convertidos) (domain: sales)';
CREATE INDEX IF NOT EXISTS ix_leads_updated_at ON crm.leads (updated_at);
CREATE INDEX IF NOT EXISTS ix_leads_campaign_id ON crm.leads (campaign_id);
CREATE INDEX IF NOT EXISTS ix_leads_owner_id ON crm.leads (owner_id);
CREATE INDEX IF NOT EXISTS ix_leads_converted_account_id ON crm.leads (converted_account_id);
CREATE INDEX IF NOT EXISTS ix_leads_converted_contact_id ON crm.leads (converted_contact_id);
CREATE INDEX IF NOT EXISTS ix_leads_converted_opportunity_id ON crm.leads (converted_opportunity_id);

-- domain: marketing
CREATE TABLE IF NOT EXISTS crm.campaign_members (
    campaign_member_id         uuid PRIMARY KEY,
    campaign_id                uuid NOT NULL,
    lead_id                    uuid,
    contact_id                 uuid,
    status                     text NOT NULL CHECK (status IN ('sent', 'opened', 'clicked', 'responded', 'unsubscribed')),
    responded_at               timestamptz,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.campaign_members IS 'Participação de leads/contatos em campanhas (domain: marketing)';
CREATE INDEX IF NOT EXISTS ix_campaign_members_updated_at ON crm.campaign_members (updated_at);
CREATE INDEX IF NOT EXISTS ix_campaign_members_campaign_id ON crm.campaign_members (campaign_id);
CREATE INDEX IF NOT EXISTS ix_campaign_members_lead_id ON crm.campaign_members (lead_id);
CREATE INDEX IF NOT EXISTS ix_campaign_members_contact_id ON crm.campaign_members (contact_id);

-- domain: sales
CREATE TABLE IF NOT EXISTS crm.opportunities (
    opportunity_id             uuid PRIMARY KEY,
    account_id                 uuid NOT NULL,
    primary_contact_id         uuid,
    owner_id                   uuid NOT NULL,
    campaign_id                uuid,
    name                       text NOT NULL,
    type                       text NOT NULL CHECK (type IN ('new_business', 'upsell', 'renewal')),
    stage                      text NOT NULL CHECK (stage IN ('prospecting', 'qualification', 'needs_analysis', 'proposal', 'negotiation', 'closed_won', 'closed_lost')),
    amount                     numeric(18,2) NOT NULL,
    currency                   text NOT NULL,
    probability                integer NOT NULL,
    expected_close_date        date NOT NULL,
    closed_at                  timestamptz,
    is_closed                  boolean NOT NULL,
    is_won                     boolean NOT NULL,
    loss_reason                text,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.opportunities IS 'Oportunidades de venda (domain: sales)';
CREATE INDEX IF NOT EXISTS ix_opportunities_updated_at ON crm.opportunities (updated_at);
CREATE INDEX IF NOT EXISTS ix_opportunities_account_id ON crm.opportunities (account_id);
CREATE INDEX IF NOT EXISTS ix_opportunities_primary_contact_id ON crm.opportunities (primary_contact_id);
CREATE INDEX IF NOT EXISTS ix_opportunities_owner_id ON crm.opportunities (owner_id);
CREATE INDEX IF NOT EXISTS ix_opportunities_campaign_id ON crm.opportunities (campaign_id);

-- domain: sales
CREATE TABLE IF NOT EXISTS crm.opportunity_line_items (
    line_item_id               uuid PRIMARY KEY,
    opportunity_id             uuid NOT NULL,
    product_id                 uuid NOT NULL,
    quantity                   integer NOT NULL,
    unit_price                 numeric(18,2) NOT NULL,
    discount_pct               numeric(5,2) NOT NULL,
    total_price                numeric(18,2) NOT NULL,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.opportunity_line_items IS 'Itens (produtos) de uma oportunidade (domain: sales)';
CREATE INDEX IF NOT EXISTS ix_opportunity_line_items_updated_at ON crm.opportunity_line_items (updated_at);
CREATE INDEX IF NOT EXISTS ix_opportunity_line_items_opportunity_id ON crm.opportunity_line_items (opportunity_id);
CREATE INDEX IF NOT EXISTS ix_opportunity_line_items_product_id ON crm.opportunity_line_items (product_id);

-- domain: sales
CREATE TABLE IF NOT EXISTS crm.orders (
    order_id                   uuid PRIMARY KEY,
    order_number               text NOT NULL,
    account_id                 uuid NOT NULL,
    opportunity_id             uuid NOT NULL,
    status                     text NOT NULL CHECK (status IN ('booked', 'activated', 'invoiced', 'cancelled')),
    total_amount               numeric(18,2) NOT NULL,
    currency                   text NOT NULL,
    booked_at                  timestamptz NOT NULL,
    activated_at               timestamptz,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.orders IS 'Pedidos gerados a partir de oportunidades ganhas (domain: sales)';
CREATE INDEX IF NOT EXISTS ix_orders_updated_at ON crm.orders (updated_at);
CREATE INDEX IF NOT EXISTS ix_orders_account_id ON crm.orders (account_id);
CREATE INDEX IF NOT EXISTS ix_orders_opportunity_id ON crm.orders (opportunity_id);

-- domain: engagement
CREATE TABLE IF NOT EXISTS crm.activities (
    activity_id                uuid PRIMARY KEY,
    activity_type              text NOT NULL CHECK (activity_type IN ('call', 'email', 'meeting', 'task', 'note')),
    subject                    text NOT NULL,
    related_entity             text NOT NULL CHECK (related_entity IN ('lead', 'opportunity', 'account', 'case')),
    related_id                 uuid NOT NULL,
    account_id                 uuid,
    contact_id                 uuid,
    owner_id                   uuid NOT NULL,
    status                     text NOT NULL CHECK (status IN ('planned', 'completed', 'cancelled')),
    due_at                     timestamptz NOT NULL,
    completed_at               timestamptz,
    duration_minutes           integer,
    outcome                    text,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.activities IS 'Atividades (ligações, e-mails, reuniões, tarefas) (domain: engagement)';
CREATE INDEX IF NOT EXISTS ix_activities_updated_at ON crm.activities (updated_at);
CREATE INDEX IF NOT EXISTS ix_activities_account_id ON crm.activities (account_id);
CREATE INDEX IF NOT EXISTS ix_activities_contact_id ON crm.activities (contact_id);
CREATE INDEX IF NOT EXISTS ix_activities_owner_id ON crm.activities (owner_id);

-- domain: service
CREATE TABLE IF NOT EXISTS crm.cases (
    case_id                    uuid PRIMARY KEY,
    case_number                text NOT NULL,
    account_id                 uuid NOT NULL,
    contact_id                 uuid,
    owner_id                   uuid NOT NULL,
    subject                    text NOT NULL,
    description                text NOT NULL,
    category                   text NOT NULL CHECK (category IN ('billing', 'technical', 'onboarding', 'feature_request', 'access')),
    priority                   text NOT NULL CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    status                     text NOT NULL CHECK (status IN ('new', 'in_progress', 'waiting_customer', 'resolved', 'closed')),
    channel                    text NOT NULL CHECK (channel IN ('email', 'phone', 'chat', 'portal')),
    opened_at                  timestamptz NOT NULL,
    first_response_at          timestamptz,
    resolved_at                timestamptz,
    closed_at                  timestamptz,
    csat_score                 integer,
    created_at                 timestamptz NOT NULL,
    updated_at                 timestamptz NOT NULL
);
COMMENT ON TABLE crm.cases IS 'Chamados de suporte / atendimento (domain: service)';
CREATE INDEX IF NOT EXISTS ix_cases_updated_at ON crm.cases (updated_at);
CREATE INDEX IF NOT EXISTS ix_cases_account_id ON crm.cases (account_id);
CREATE INDEX IF NOT EXISTS ix_cases_contact_id ON crm.cases (contact_id);
CREATE INDEX IF NOT EXISTS ix_cases_owner_id ON crm.cases (owner_id);

-- Foreign keys (deferrable: the generator writes whole business transactions)
ALTER TABLE crm.users ADD CONSTRAINT fk_users_team_id FOREIGN KEY (team_id) REFERENCES crm.teams DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.accounts ADD CONSTRAINT fk_accounts_owner_id FOREIGN KEY (owner_id) REFERENCES crm.users DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.contacts ADD CONSTRAINT fk_contacts_account_id FOREIGN KEY (account_id) REFERENCES crm.accounts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.contacts ADD CONSTRAINT fk_contacts_owner_id FOREIGN KEY (owner_id) REFERENCES crm.users DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.campaigns ADD CONSTRAINT fk_campaigns_owner_id FOREIGN KEY (owner_id) REFERENCES crm.users DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.leads ADD CONSTRAINT fk_leads_campaign_id FOREIGN KEY (campaign_id) REFERENCES crm.campaigns DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.leads ADD CONSTRAINT fk_leads_owner_id FOREIGN KEY (owner_id) REFERENCES crm.users DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.leads ADD CONSTRAINT fk_leads_converted_account_id FOREIGN KEY (converted_account_id) REFERENCES crm.accounts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.leads ADD CONSTRAINT fk_leads_converted_contact_id FOREIGN KEY (converted_contact_id) REFERENCES crm.contacts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.leads ADD CONSTRAINT fk_leads_converted_opportunity_id FOREIGN KEY (converted_opportunity_id) REFERENCES crm.opportunities DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.campaign_members ADD CONSTRAINT fk_campaign_members_campaign_id FOREIGN KEY (campaign_id) REFERENCES crm.campaigns DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.campaign_members ADD CONSTRAINT fk_campaign_members_lead_id FOREIGN KEY (lead_id) REFERENCES crm.leads DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.campaign_members ADD CONSTRAINT fk_campaign_members_contact_id FOREIGN KEY (contact_id) REFERENCES crm.contacts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.opportunities ADD CONSTRAINT fk_opportunities_account_id FOREIGN KEY (account_id) REFERENCES crm.accounts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.opportunities ADD CONSTRAINT fk_opportunities_primary_contact_id FOREIGN KEY (primary_contact_id) REFERENCES crm.contacts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.opportunities ADD CONSTRAINT fk_opportunities_owner_id FOREIGN KEY (owner_id) REFERENCES crm.users DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.opportunities ADD CONSTRAINT fk_opportunities_campaign_id FOREIGN KEY (campaign_id) REFERENCES crm.campaigns DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.opportunity_line_items ADD CONSTRAINT fk_opportunity_line_items_opportunity_id FOREIGN KEY (opportunity_id) REFERENCES crm.opportunities DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.opportunity_line_items ADD CONSTRAINT fk_opportunity_line_items_product_id FOREIGN KEY (product_id) REFERENCES crm.products DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.orders ADD CONSTRAINT fk_orders_account_id FOREIGN KEY (account_id) REFERENCES crm.accounts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.orders ADD CONSTRAINT fk_orders_opportunity_id FOREIGN KEY (opportunity_id) REFERENCES crm.opportunities DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.activities ADD CONSTRAINT fk_activities_account_id FOREIGN KEY (account_id) REFERENCES crm.accounts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.activities ADD CONSTRAINT fk_activities_contact_id FOREIGN KEY (contact_id) REFERENCES crm.contacts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.activities ADD CONSTRAINT fk_activities_owner_id FOREIGN KEY (owner_id) REFERENCES crm.users DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.cases ADD CONSTRAINT fk_cases_account_id FOREIGN KEY (account_id) REFERENCES crm.accounts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.cases ADD CONSTRAINT fk_cases_contact_id FOREIGN KEY (contact_id) REFERENCES crm.contacts DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE crm.cases ADD CONSTRAINT fk_cases_owner_id FOREIGN KEY (owner_id) REFERENCES crm.users DEFERRABLE INITIALLY DEFERRED;

-- Transactional outbox: every state change is written with its domain event in
-- the same transaction; `crm-synth relay` publishes pending rows to Redpanda.
CREATE TABLE IF NOT EXISTS crm.outbox (
    id                         bigserial PRIMARY KEY,
    event_id                   uuid NOT NULL UNIQUE,
    topic                      text NOT NULL,
    message_key                text NOT NULL,
    payload                    jsonb NOT NULL,
    created_at                 timestamptz NOT NULL DEFAULT now(),
    published_at               timestamptz
);
CREATE INDEX IF NOT EXISTS ix_outbox_pending ON crm.outbox (id) WHERE published_at IS NULL;

RESET ROLE;
