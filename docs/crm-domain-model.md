# Modelo de domínio do CRM

Fonte única: a especificação de entidades abaixo gera
`services/synthetic-data-generator/src/crm_synth/models.py`,
`infra/postgres/init/sql/crm_schema.sql` e os modelos source-aligned do dbt.
Ao alterar uma entidade, atualize os três artefatos juntos.

| Domínio | Entidade | Tabela OLTP | Tópico Redpanda | Landing (eventos) | Landing (CDC) |
|---|---|---|---|---|---|
| organization | team | `crm.teams` | `crm.organization.team.v1` | `landing.crm_events__organization_team_v1` | `landing.crm_cdc__teams` |
| organization | user | `crm.users` | `crm.organization.user.v1` | `landing.crm_events__organization_user_v1` | `landing.crm_cdc__users` |
| customer | account | `crm.accounts` | `crm.customer.account.v1` | `landing.crm_events__customer_account_v1` | `landing.crm_cdc__accounts` |
| customer | contact | `crm.contacts` | `crm.customer.contact.v1` | `landing.crm_events__customer_contact_v1` | `landing.crm_cdc__contacts` |
| product | product | `crm.products` | `crm.product.product.v1` | `landing.crm_events__product_product_v1` | `landing.crm_cdc__products` |
| marketing | campaign | `crm.campaigns` | `crm.marketing.campaign.v1` | `landing.crm_events__marketing_campaign_v1` | `landing.crm_cdc__campaigns` |
| sales | lead | `crm.leads` | `crm.sales.lead.v1` | `landing.crm_events__sales_lead_v1` | `landing.crm_cdc__leads` |
| marketing | campaign_member | `crm.campaign_members` | `crm.marketing.campaign_member.v1` | `landing.crm_events__marketing_campaign_member_v1` | `landing.crm_cdc__campaign_members` |
| sales | opportunity | `crm.opportunities` | `crm.sales.opportunity.v1` | `landing.crm_events__sales_opportunity_v1` | `landing.crm_cdc__opportunities` |
| sales | opportunity_line_item | `crm.opportunity_line_items` | `crm.sales.opportunity_line_item.v1` | `landing.crm_events__sales_opportunity_line_item_v1` | `landing.crm_cdc__opportunity_line_items` |
| sales | order | `crm.orders` | `crm.sales.order.v1` | `landing.crm_events__sales_order_v1` | `landing.crm_cdc__orders` |
| engagement | activity | `crm.activities` | `crm.engagement.activity.v1` | `landing.crm_events__engagement_activity_v1` | `landing.crm_cdc__activities` |
| service | case | `crm.cases` | `crm.service.case.v1` | `landing.crm_events__service_case_v1` | `landing.crm_cdc__cases` |

## team — Times comerciais / de atendimento

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `team_id` | uuid | não | PK |
| `name` | text | não |  |
| `function` | text | não | sales, customer_success, support, marketing |
| `region` | text | não | south, southeast, northeast, midwest, north |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## user — Usuários internos do CRM (vendedores, agentes, marketing)

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `user_id` | uuid | não | PK |
| `team_id` | uuid | não | FK → teams |
| `full_name` | text | não |  |
| `email` | text | não | **PII** |
| `role` | text | não | sdr, account_executive, account_manager, support_agent, marketing_manager, sales_manager |
| `is_active` | boolean | não |  |
| `hired_at` | date | não |  |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## account — Empresas clientes e prospects

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `account_id` | uuid | não | PK |
| `name` | text | não |  |
| `tax_id` | text | não | **PII** |
| `industry` | text | não | technology, retail, finance, healthcare, manufacturing, education, logistics, agribusiness, services |
| `segment` | text | não | smb, mid_market, enterprise |
| `employee_count` | integer | não |  |
| `annual_revenue` | numeric(18,2) | não |  |
| `website` | text | sim |  |
| `billing_city` | text | não |  |
| `billing_state` | text | não |  |
| `billing_country` | text | não |  |
| `owner_id` | uuid | não | FK → users |
| `status` | text | não | prospect, customer, churned |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## contact — Pessoas de contato nas contas

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `contact_id` | uuid | não | PK |
| `account_id` | uuid | não | FK → accounts |
| `first_name` | text | não | **PII** |
| `last_name` | text | não | **PII** |
| `email` | text | não | **PII** |
| `phone` | text | sim | **PII** |
| `job_title` | text | não |  |
| `is_primary` | boolean | não |  |
| `owner_id` | uuid | não | FK → users |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## product — Catálogo de produtos e serviços

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `product_id` | uuid | não | PK |
| `sku` | text | não |  |
| `name` | text | não |  |
| `family` | text | não | platform, add_on, services, support |
| `unit_price` | numeric(18,2) | não |  |
| `currency` | text | não |  |
| `billing_period` | text | não | one_time, monthly, annual |
| `is_active` | boolean | não |  |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## campaign — Campanhas de marketing

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `campaign_id` | uuid | não | PK |
| `name` | text | não |  |
| `channel` | text | não | email, paid_search, social, event, webinar, content, partner |
| `status` | text | não | planned, active, completed, aborted |
| `budget` | numeric(18,2) | não |  |
| `actual_cost` | numeric(18,2) | não |  |
| `start_date` | date | não |  |
| `end_date` | date | não |  |
| `owner_id` | uuid | não | FK → users |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## lead — Leads (potenciais clientes ainda não convertidos)

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `lead_id` | uuid | não | PK |
| `first_name` | text | não | **PII** |
| `last_name` | text | não | **PII** |
| `email` | text | não | **PII** |
| `phone` | text | sim | **PII** |
| `company_name` | text | não |  |
| `job_title` | text | sim |  |
| `source` | text | não | website, campaign, referral, event, outbound, partner |
| `status` | text | não | new, contacted, qualified, disqualified, converted |
| `score` | integer | não |  |
| `campaign_id` | uuid | sim | FK → campaigns |
| `owner_id` | uuid | não | FK → users |
| `converted_account_id` | uuid | sim | FK → accounts |
| `converted_contact_id` | uuid | sim | FK → contacts |
| `converted_opportunity_id` | uuid | sim | FK → opportunities |
| `converted_at` | timestamptz | sim |  |
| `disqualified_reason` | text | sim |  |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## campaign_member — Participação de leads/contatos em campanhas

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `campaign_member_id` | uuid | não | PK |
| `campaign_id` | uuid | não | FK → campaigns |
| `lead_id` | uuid | sim | FK → leads |
| `contact_id` | uuid | sim | FK → contacts |
| `status` | text | não | sent, opened, clicked, responded, unsubscribed |
| `responded_at` | timestamptz | sim |  |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## opportunity — Oportunidades de venda

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `opportunity_id` | uuid | não | PK |
| `account_id` | uuid | não | FK → accounts |
| `primary_contact_id` | uuid | sim | FK → contacts |
| `owner_id` | uuid | não | FK → users |
| `campaign_id` | uuid | sim | FK → campaigns |
| `name` | text | não |  |
| `type` | text | não | new_business, upsell, renewal |
| `stage` | text | não | prospecting, qualification, needs_analysis, proposal, negotiation, closed_won, closed_lost |
| `amount` | numeric(18,2) | não |  |
| `currency` | text | não |  |
| `probability` | integer | não |  |
| `expected_close_date` | date | não |  |
| `closed_at` | timestamptz | sim |  |
| `is_closed` | boolean | não |  |
| `is_won` | boolean | não |  |
| `loss_reason` | text | sim |  |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## opportunity_line_item — Itens (produtos) de uma oportunidade

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `line_item_id` | uuid | não | PK |
| `opportunity_id` | uuid | não | FK → opportunities |
| `product_id` | uuid | não | FK → products |
| `quantity` | integer | não |  |
| `unit_price` | numeric(18,2) | não |  |
| `discount_pct` | numeric(5,2) | não |  |
| `total_price` | numeric(18,2) | não |  |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## order — Pedidos gerados a partir de oportunidades ganhas

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `order_id` | uuid | não | PK |
| `order_number` | text | não |  |
| `account_id` | uuid | não | FK → accounts |
| `opportunity_id` | uuid | não | FK → opportunities |
| `status` | text | não | booked, activated, invoiced, cancelled |
| `total_amount` | numeric(18,2) | não |  |
| `currency` | text | não |  |
| `booked_at` | timestamptz | não |  |
| `activated_at` | timestamptz | sim |  |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## activity — Atividades (ligações, e-mails, reuniões, tarefas)

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `activity_id` | uuid | não | PK |
| `activity_type` | text | não | call, email, meeting, task, note |
| `subject` | text | não |  |
| `related_entity` | text | não | lead, opportunity, account, case |
| `related_id` | uuid | não |  |
| `account_id` | uuid | sim | FK → accounts |
| `contact_id` | uuid | sim | FK → contacts |
| `owner_id` | uuid | não | FK → users |
| `status` | text | não | planned, completed, cancelled |
| `due_at` | timestamptz | não |  |
| `completed_at` | timestamptz | sim |  |
| `duration_minutes` | integer | sim |  |
| `outcome` | text | sim |  |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

## case — Chamados de suporte / atendimento

| Coluna | Tipo | Nulo | Observação |
|---|---|---|---|
| `case_id` | uuid | não | PK |
| `case_number` | text | não |  |
| `account_id` | uuid | não | FK → accounts |
| `contact_id` | uuid | sim | FK → contacts |
| `owner_id` | uuid | não | FK → users |
| `subject` | text | não |  |
| `description` | text | não |  |
| `category` | text | não | billing, technical, onboarding, feature_request, access |
| `priority` | text | não | low, medium, high, urgent |
| `status` | text | não | new, in_progress, waiting_customer, resolved, closed |
| `channel` | text | não | email, phone, chat, portal |
| `opened_at` | timestamptz | não |  |
| `first_response_at` | timestamptz | sim |  |
| `resolved_at` | timestamptz | sim |  |
| `closed_at` | timestamptz | sim |  |
| `csat_score` | integer | sim |  |
| `created_at` | timestamptz | não |  |
| `updated_at` | timestamptz | não |  |

