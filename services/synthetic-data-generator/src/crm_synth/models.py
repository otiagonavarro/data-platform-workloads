"""CRM entity models.

GENERATED from the entity spec (see docs/crm-domain-model.md). Keep in sync with
infra/postgres/init/sql/crm_schema.sql and transformation/dbt/models/source_aligned.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CrmEntity(BaseModel):
    model_config = ConfigDict(validate_assignment=True, extra="forbid")


class Team(CrmEntity):
    """Times comerciais / de atendimento."""

    team_id: UUID
    name: str
    function: Literal["sales", "customer_success", "support", "marketing"]
    region: Literal["south", "southeast", "northeast", "midwest", "north"]
    created_at: datetime
    updated_at: datetime


class User(CrmEntity):
    """Usuários internos do CRM (vendedores, agentes, marketing)."""

    user_id: UUID
    team_id: UUID
    full_name: str
    email: str
    role: Literal["sdr", "account_executive", "account_manager", "support_agent", "marketing_manager", "sales_manager"]
    is_active: bool
    hired_at: date
    created_at: datetime
    updated_at: datetime


class Account(CrmEntity):
    """Empresas clientes e prospects."""

    account_id: UUID
    name: str
    tax_id: str
    industry: Literal[
        "technology",
        "retail",
        "finance",
        "healthcare",
        "manufacturing",
        "education",
        "logistics",
        "agribusiness",
        "services",
    ]
    segment: Literal["smb", "mid_market", "enterprise"]
    employee_count: int
    annual_revenue: Decimal
    website: str | None = None
    billing_city: str
    billing_state: str
    billing_country: str
    owner_id: UUID
    status: Literal["prospect", "customer", "churned"]
    created_at: datetime
    updated_at: datetime


class Contact(CrmEntity):
    """Pessoas de contato nas contas."""

    contact_id: UUID
    account_id: UUID
    first_name: str
    last_name: str
    email: str
    phone: str | None = None
    job_title: str
    is_primary: bool
    owner_id: UUID
    created_at: datetime
    updated_at: datetime


class Product(CrmEntity):
    """Catálogo de produtos e serviços."""

    product_id: UUID
    sku: str
    name: str
    family: Literal["platform", "add_on", "services", "support"]
    unit_price: Decimal
    currency: str
    billing_period: Literal["one_time", "monthly", "annual"]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class Campaign(CrmEntity):
    """Campanhas de marketing."""

    campaign_id: UUID
    name: str
    channel: Literal["email", "paid_search", "social", "event", "webinar", "content", "partner"]
    status: Literal["planned", "active", "completed", "aborted"]
    budget: Decimal
    actual_cost: Decimal
    start_date: date
    end_date: date
    owner_id: UUID
    created_at: datetime
    updated_at: datetime


class Lead(CrmEntity):
    """Leads (potenciais clientes ainda não convertidos)."""

    lead_id: UUID
    first_name: str
    last_name: str
    email: str
    phone: str | None = None
    company_name: str
    job_title: str | None = None
    source: Literal["website", "campaign", "referral", "event", "outbound", "partner"]
    status: Literal["new", "contacted", "qualified", "disqualified", "converted"]
    score: int
    campaign_id: UUID | None = None
    owner_id: UUID
    converted_account_id: UUID | None = None
    converted_contact_id: UUID | None = None
    converted_opportunity_id: UUID | None = None
    converted_at: datetime | None = None
    disqualified_reason: str | None = None
    created_at: datetime
    updated_at: datetime


class CampaignMember(CrmEntity):
    """Participação de leads/contatos em campanhas."""

    campaign_member_id: UUID
    campaign_id: UUID
    lead_id: UUID | None = None
    contact_id: UUID | None = None
    status: Literal["sent", "opened", "clicked", "responded", "unsubscribed"]
    responded_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class Opportunity(CrmEntity):
    """Oportunidades de venda."""

    opportunity_id: UUID
    account_id: UUID
    primary_contact_id: UUID | None = None
    owner_id: UUID
    campaign_id: UUID | None = None
    name: str
    type: Literal["new_business", "upsell", "renewal"]
    stage: Literal[
        "prospecting", "qualification", "needs_analysis", "proposal", "negotiation", "closed_won", "closed_lost"
    ]
    amount: Decimal
    currency: str
    probability: int
    expected_close_date: date
    closed_at: datetime | None = None
    is_closed: bool
    is_won: bool
    loss_reason: str | None = None
    created_at: datetime
    updated_at: datetime


class OpportunityLineItem(CrmEntity):
    """Itens (produtos) de uma oportunidade."""

    line_item_id: UUID
    opportunity_id: UUID
    product_id: UUID
    quantity: int
    unit_price: Decimal
    discount_pct: Decimal
    total_price: Decimal
    created_at: datetime
    updated_at: datetime


class Order(CrmEntity):
    """Pedidos gerados a partir de oportunidades ganhas."""

    order_id: UUID
    order_number: str
    account_id: UUID
    opportunity_id: UUID
    status: Literal["booked", "activated", "invoiced", "cancelled"]
    total_amount: Decimal
    currency: str
    booked_at: datetime
    activated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class Activity(CrmEntity):
    """Atividades (ligações, e-mails, reuniões, tarefas)."""

    activity_id: UUID
    activity_type: Literal["call", "email", "meeting", "task", "note"]
    subject: str
    related_entity: Literal["lead", "opportunity", "account", "case"]
    related_id: UUID
    account_id: UUID | None = None
    contact_id: UUID | None = None
    owner_id: UUID
    status: Literal["planned", "completed", "cancelled"]
    due_at: datetime
    completed_at: datetime | None = None
    duration_minutes: int | None = None
    outcome: str | None = None
    created_at: datetime
    updated_at: datetime


class Case(CrmEntity):
    """Chamados de suporte / atendimento."""

    case_id: UUID
    case_number: str
    account_id: UUID
    contact_id: UUID | None = None
    owner_id: UUID
    subject: str
    description: str
    category: Literal["billing", "technical", "onboarding", "feature_request", "access"]
    priority: Literal["low", "medium", "high", "urgent"]
    status: Literal["new", "in_progress", "waiting_customer", "resolved", "closed"]
    channel: Literal["email", "phone", "chat", "portal"]
    opened_at: datetime
    first_response_at: datetime | None = None
    resolved_at: datetime | None = None
    closed_at: datetime | None = None
    csat_score: int | None = None
    created_at: datetime
    updated_at: datetime
