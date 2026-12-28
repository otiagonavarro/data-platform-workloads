"""Registro das entidades: domínio, tabela, PK e tópico."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel

from crm_synth import models as m


@dataclass(frozen=True)
class EntitySpec:
    name: str
    domain: str
    table: str
    pk: str
    model: type[BaseModel]

    @property
    def topic(self) -> str:
        return f"crm.{self.domain}.{self.name}.v1"

    @property
    def schema_id(self) -> str:
        return f"urn:crm:events:{self.domain}:{self.name}:v1"


ENTITIES: tuple[EntitySpec, ...] = (
    EntitySpec("team", "organization", "teams", "team_id", m.Team),
    EntitySpec("user", "organization", "users", "user_id", m.User),
    EntitySpec("account", "customer", "accounts", "account_id", m.Account),
    EntitySpec("contact", "customer", "contacts", "contact_id", m.Contact),
    EntitySpec("product", "product", "products", "product_id", m.Product),
    EntitySpec("campaign", "marketing", "campaigns", "campaign_id", m.Campaign),
    EntitySpec("opportunity", "sales", "opportunities", "opportunity_id", m.Opportunity),
    EntitySpec("lead", "sales", "leads", "lead_id", m.Lead),
    EntitySpec("campaign_member", "marketing", "campaign_members", "campaign_member_id", m.CampaignMember),
    EntitySpec("opportunity_line_item", "sales", "opportunity_line_items", "line_item_id", m.OpportunityLineItem),
    EntitySpec("order", "sales", "orders", "order_id", m.Order),
    EntitySpec("activity", "engagement", "activities", "activity_id", m.Activity),
    EntitySpec("case", "service", "cases", "case_id", m.Case),
)

_BY_MODEL = {s.model: s for s in ENTITIES}
BY_NAME = {s.name: s for s in ENTITIES}


def spec_for(entity: BaseModel) -> EntitySpec:
    return _BY_MODEL[type(entity)]
