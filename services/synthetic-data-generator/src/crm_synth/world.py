"""Simulação do CRM: mantém o estado e produz mudanças de negócio coerentes."""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID, uuid4

from faker import Faker
from pydantic import BaseModel

from crm_synth import models as m
from crm_synth.clock import Clock
from crm_synth.events import Change

CENT = Decimal("0.01")
STAGES = ["prospecting", "qualification", "needs_analysis", "proposal", "negotiation"]
STAGE_PROB = {"prospecting": 10, "qualification": 20, "needs_analysis": 40, "proposal": 60, "negotiation": 80}
SLA_FIRST_RESPONSE_H = {"urgent": 1, "high": 4, "medium": 8, "low": 24}

SCALES = {
    # times, usuários por time, produtos, campanhas, contas, ações no backfill
    "xs": dict(teams=2, users_per_team=3, products=8, campaigns=3, accounts=20, actions=300),
    "small": dict(teams=4, users_per_team=5, products=25, campaigns=8, accounts=200, actions=5_000),
    "medium": dict(teams=8, users_per_team=8, products=60, campaigns=20, accounts=2_000, actions=60_000),
    "large": dict(teams=16, users_per_team=12, products=120, campaigns=60, accounts=20_000, actions=600_000),
}


def money(value: float) -> Decimal:
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass
class State:
    teams: dict[UUID, m.Team] = field(default_factory=dict)
    users: dict[UUID, m.User] = field(default_factory=dict)
    accounts: dict[UUID, m.Account] = field(default_factory=dict)
    contacts: dict[UUID, m.Contact] = field(default_factory=dict)
    contacts_by_account: dict[UUID, list[UUID]] = field(default_factory=dict)
    products: dict[UUID, m.Product] = field(default_factory=dict)
    campaigns: dict[UUID, m.Campaign] = field(default_factory=dict)
    open_leads: dict[UUID, m.Lead] = field(default_factory=dict)
    open_opps: dict[UUID, m.Opportunity] = field(default_factory=dict)
    open_orders: dict[UUID, m.Order] = field(default_factory=dict)
    open_cases: dict[UUID, m.Case] = field(default_factory=dict)
    planned_activities: dict[UUID, m.Activity] = field(default_factory=dict)
    seq: dict[str, int] = field(default_factory=lambda: {"order": 0, "case": 0})


class CrmWorld:
    def __init__(self, clock: Clock, seed: int | None = None, locale: str = "pt_BR") -> None:
        self.clock = clock
        self.rng = random.Random(seed)
        self.fake = Faker(locale)
        if seed is not None:
            self.fake.seed_instance(seed)
        self.s = State()

    # ------------------------------------------------------------------ helpers
    def _id(self) -> UUID:
        return UUID(int=self.rng.getrandbits(128), version=4) if self.rng else uuid4()

    def _now(self):
        return self.clock.now()

    def _change(self, entity: BaseModel, operation: str, action: str) -> Change:
        # snapshot imutável: a entidade em memória continua mudando nas próximas ações
        return Change(entity=entity.model_copy(), operation=operation, action=action, at=self._now()) # type: ignore

    def _touch(self, entity: BaseModel, action: str, **updates) -> Change:
        for k, v in updates.items():
            setattr(entity, k, v)
        entity.updated_at = self._now() # type: ignore
        return self._change(entity, "updated", action)

    def _users(self, *roles: str) -> list[m.User]:
        users = [u for u in self.s.users.values() if u.is_active and u.role in roles]
        return users or [u for u in self.s.users.values() if u.is_active]

    def _pick_user(self, *roles: str) -> m.User:
        return self.rng.choice(self._users(*roles))

    def _weighted(self, options: dict[str, float]) -> str:
        return self.rng.choices(list(options), weights=list(options.values()))[0]

    @property
    def is_empty(self) -> bool:
        return not self.s.accounts

    # ------------------------------------------------------------- bootstrap
    def bootstrap(self, scale: str = "small") -> list[Change]:
        cfg = SCALES[scale]
        out: list[Change] = []
        functions = ["sales", "sales", "customer_success", "support", "marketing"]
        role_by_function = {
            "sales": ["sdr", "account_executive", "account_executive", "sales_manager"],
            "customer_success": ["account_manager"],
            "support": ["support_agent"],
            "marketing": ["marketing_manager"],
        }
        for i in range(cfg["teams"]):
            now = self._now()
            fn = functions[i % len(functions)]
            team = m.Team(
                team_id=self._id(),
                name=f"{fn.replace('_', ' ').title()} {self.fake.city()}",
                function=fn, # type: ignore
                region=self.rng.choice(["south", "southeast", "northeast", "midwest", "north"]),
                created_at=now,
                updated_at=now,
            )
            self.s.teams[team.team_id] = team
            out.append(self._change(team, "created", "created"))
            out.extend(
                self.new_user(team, self.rng.choice(role_by_function[fn]))
                for _ in range(cfg["users_per_team"])
            )
        out.extend(self.new_product() for _ in range(cfg["products"]))
        for _ in range(cfg["campaigns"]):
            out.extend(self.new_campaign())
        for _ in range(cfg["accounts"]):
            out.extend(self.new_account(status=self._weighted({"prospect": 0.6, "customer": 0.35, "churned": 0.05})))
        return out

    def new_user(self, team: m.Team, role: str) -> Change:
        now = self._now()
        name = self.fake.name()
        user = m.User(
            user_id=self._id(),
            team_id=team.team_id,
            full_name=name,
            email=f"{self.fake.user_name()}.{self.rng.randint(1, 9999)}@crm-demo.local",
            role=role, # type: ignore
            is_active=True,
            hired_at=(now - timedelta(days=self.rng.randint(30, 2000))).date(),
            created_at=now,
            updated_at=now,
        )
        self.s.users[user.user_id] = user
        return self._change(user, "created", "created")

    def new_product(self) -> Change:
        now = self._now()
        family = self._weighted({"platform": 0.3, "add_on": 0.35, "services": 0.2, "support": 0.15})
        period = {"platform": "annual", "add_on": "monthly", "services": "one_time", "support": "annual"}[family]
        product = m.Product(
            product_id=self._id(),
            sku=f"{family[:3].upper()}-{self.rng.randint(10000, 99999)}",
            name=f"{self.fake.catch_phrase().split()[0].title()} {family.replace('_', '-').title()}",
            family=family, # type: ignore
            unit_price=money(self.rng.lognormvariate(7, 1)),
            currency="BRL",
            billing_period=period, # type: ignore
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        self.s.products[product.product_id] = product
        return self._change(product, "created", "created")

    def new_campaign(self) -> list[Change]:
        now = self._now()
        start = (now + timedelta(days=self.rng.randint(-20, 15))).date()
        status = "active" if start <= now.date() else "planned"
        budget = money(self.rng.uniform(5_000, 250_000))
        campaign = m.Campaign(
            campaign_id=self._id(),
            name=f"{self.fake.bs().title()} {now:%Y-%m}",
            channel=self.rng.choice(["email", "paid_search", "social", "event", "webinar", "content", "partner"]),
            status=status,
            budget=budget,
            actual_cost=money(0),
            start_date=start,
            end_date=start + timedelta(days=self.rng.randint(14, 90)),
            owner_id=self._pick_user("marketing_manager").user_id,
            created_at=now,
            updated_at=now,
        )
        self.s.campaigns[campaign.campaign_id] = campaign
        return [self._change(campaign, "created", "created")]

    def new_account(self, status: str = "prospect", name: str | None = None) -> list[Change]:
        now = self._now()
        segment = self._weighted({"smb": 0.6, "mid_market": 0.3, "enterprise": 0.1})
        employees = {"smb": (5, 100), "mid_market": (100, 1000), "enterprise": (1000, 50000)}[segment]
        n_emp = self.rng.randint(*employees)
        company = name or self.fake.company()
        account = m.Account(
            account_id=self._id(),
            name=company,
            tax_id=self.fake.cnpj(),
            industry=self.rng.choice(
                [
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
            ),
            segment=segment, # type: ignore
            employee_count=n_emp,
            annual_revenue=money(n_emp * self.rng.uniform(80_000, 400_000)),
            website=f"https://www.{self.fake.domain_name()}" if self.rng.random() < 0.85 else None,
            billing_city=self.fake.city(),
            billing_state=self.fake.estado_sigla(),
            billing_country="BR",
            owner_id=self._pick_user("account_executive", "account_manager").user_id,
            status=status, # type: ignore
            created_at=now,
            updated_at=now,
        )
        self.s.accounts[account.account_id] = account
        out = [self._change(account, "created", "created")]
        out.extend(
            self.new_contact(account, is_primary=i == 0)
            for i in range(self.rng.randint(1, 4))
        )
        return out

    def new_contact(
        self,
        account: m.Account,
        is_primary: bool = False,
        first: str | None = None,
        last: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        job_title: str | None = None,
    ) -> Change:
        now = self._now()
        first = first or self.fake.first_name()
        last = last or self.fake.last_name()
        contact = m.Contact(
            contact_id=self._id(),
            account_id=account.account_id,
            first_name=first,
            last_name=last,
            email=email or f"{first}.{last}@{self.fake.free_email_domain()}".lower().replace(" ", ""),
            phone=phone or (self.fake.cellphone_number() if self.rng.random() < 0.7 else None),
            job_title=job_title or self.fake.job()[:80],
            is_primary=is_primary,
            owner_id=account.owner_id,
            created_at=now,
            updated_at=now,
        )
        self.s.contacts[contact.contact_id] = contact
        self.s.contacts_by_account.setdefault(account.account_id, []).append(contact.contact_id)
        return self._change(contact, "created", "created")

    # --------------------------------------------------------------- actions
    def actions(self) -> dict[Callable[[], list[Change]], float]:
        return {
            self.act_new_lead: 18,
            self.act_work_lead: 22,
            self.act_advance_opportunity: 20,
            self.act_upsell_opportunity: 3,
            self.act_log_activity: 18,
            self.act_complete_activity: 10,
            self.act_open_case: 7,
            self.act_progress_case: 9,
            self.act_progress_order: 3,
            self.act_campaign_lifecycle: 1.5,
            self.act_update_account: 2,
            self.act_new_account: 1,
            self.act_campaign_engagement: 4,
        }

    def step(self) -> list[Change]:
        acts = self.actions()
        for _ in range(5):  # tenta outra ação se a escolhida não tiver alvo
            act = self.rng.choices(list(acts), weights=list(acts.values()))[0]
            if changes := act():
                return changes
        return []

    def act_new_account(self) -> list[Change]:
        return self.new_account()

    def act_new_lead(self) -> list[Change]:
        now = self._now()
        active = [c for c in self.s.campaigns.values() if c.status == "active"]
        campaign = self.rng.choice(active) if active and self.rng.random() < 0.6 else None
        first, last = self.fake.first_name(), self.fake.last_name()
        lead = m.Lead(
            lead_id=self._id(),
            first_name=first,
            last_name=last,
            email=f"{first}.{last}@{self.fake.free_email_domain()}".lower().replace(" ", ""),
            phone=self.fake.cellphone_number() if self.rng.random() < 0.6 else None,
            company_name=self.fake.company(),
            job_title=self.fake.job()[:80] if self.rng.random() < 0.8 else None,
            source="campaign"
            if campaign
            else self._weighted({"website": 0.4, "referral": 0.2, "event": 0.1, "outbound": 0.2, "partner": 0.1}), # type: ignore
            status="new",
            score=self.rng.randint(0, 40),
            campaign_id=campaign.campaign_id if campaign else None,
            owner_id=self._pick_user("sdr").user_id,
            created_at=now,
            updated_at=now,
        )
        self.s.open_leads[lead.lead_id] = lead
        out = [self._change(lead, "created", "created")]
        if campaign:
            member = m.CampaignMember(
                campaign_member_id=self._id(),
                campaign_id=campaign.campaign_id,
                lead_id=lead.lead_id,
                status="responded",
                responded_at=now,
                created_at=now,
                updated_at=now,
            )
            out.append(self._change(member, "created", "created"))
        return out

    def act_work_lead(self) -> list[Change]:
        if not self.s.open_leads:
            return []
        lead = self.s.open_leads[self.rng.choice(list(self.s.open_leads))]
        if lead.status == "new":
            return [
                self._touch(lead, "contacted", status="contacted", score=min(100, lead.score + self.rng.randint(5, 25)))
            ]
        if lead.status == "contacted":
            if self.rng.random() < 0.35:
                del self.s.open_leads[lead.lead_id]
                reason = self.rng.choice(["no_budget", "no_fit", "unresponsive", "competitor", "duplicate"])
                return [self._touch(lead, "disqualified", status="disqualified", disqualified_reason=reason)]
            return [
                self._touch(
                    lead, "qualified", status="qualified", score=min(100, lead.score + self.rng.randint(15, 40))
                )
            ]
        return self._convert_lead(lead)

    def _convert_lead(self, lead: m.Lead) -> list[Change]:
        out = self.new_account(status="prospect", name=lead.company_name)
        account = self.s.accounts[out[0].entity.account_id] # type: ignore
        contact_change = self.new_contact(
            account, True, lead.first_name, lead.last_name, lead.email, lead.phone, lead.job_title
        )
        out.append(contact_change)
        opp_changes = self._new_opportunity(account, contact_change.entity.contact_id, "new_business", lead.campaign_id) # type: ignore
        out.extend(opp_changes)
        del self.s.open_leads[lead.lead_id]
        out.append(
            self._touch(
                lead,
                "converted",
                status="converted",
                converted_account_id=account.account_id,
                converted_contact_id=contact_change.entity.contact_id, # type: ignore
                converted_opportunity_id=opp_changes[0].entity.opportunity_id, # type: ignore
                converted_at=self._now(),
            )
        )
        return out

    def _new_opportunity(
        self, account: m.Account, contact_id: UUID | None, opp_type: str, campaign_id: UUID | None = None
    ) -> list[Change]:
        now = self._now()
        opp = m.Opportunity(
            opportunity_id=self._id(),
            account_id=account.account_id,
            primary_contact_id=contact_id,
            owner_id=self._pick_user("account_executive").user_id,
            campaign_id=campaign_id,
            name=f"{account.name} - {opp_type.replace('_', ' ')}",
            type=opp_type, # type: ignore
            stage="prospecting",
            amount=money(0),
            currency="BRL",
            probability=STAGE_PROB["prospecting"],
            expected_close_date=(now + timedelta(days=self.rng.randint(20, 120))).date(),
            is_closed=False,
            is_won=False,
            created_at=now,
            updated_at=now,
        )
        items: list[Change] = []
        total = Decimal(0)
        seg_mult = {"smb": 1, "mid_market": 4, "enterprise": 15}[account.segment]
        for product in self.rng.sample(
            list(self.s.products.values()), k=min(len(self.s.products), self.rng.randint(1, 4))
        ):
            qty = self.rng.randint(1, 10) * seg_mult
            discount = money(self.rng.choice([0, 0, 5, 10, 15, 20]))
            line_total = money(float(product.unit_price) * qty * (1 - float(discount) / 100))
            total += line_total
            li = m.OpportunityLineItem(
                line_item_id=self._id(),
                opportunity_id=opp.opportunity_id,
                product_id=product.product_id,
                quantity=qty,
                unit_price=product.unit_price,
                discount_pct=discount,
                total_price=line_total,
                created_at=now,
                updated_at=now,
            )
            items.append(self._change(li, "created", "created"))
        opp.amount = money(float(total))
        self.s.open_opps[opp.opportunity_id] = opp
        return [self._change(opp, "created", "created"), *items]

    def act_upsell_opportunity(self) -> list[Change]:
        customers = [a for a in self.s.accounts.values() if a.status == "customer"]
        if not customers:
            return []
        account = self.rng.choice(customers)
        contacts = self.s.contacts_by_account.get(account.account_id) or [None]
        return self._new_opportunity(account, contacts[0], self.rng.choice(["upsell", "renewal"]))

    def act_advance_opportunity(self) -> list[Change]:
        if not self.s.open_opps:
            return []
        opp = self.s.open_opps[self.rng.choice(list(self.s.open_opps))]
        lose_p = 0.12 if opp.type == "new_business" else 0.06
        if self.rng.random() < lose_p:
            del self.s.open_opps[opp.opportunity_id]
            return [
                self._touch(
                    opp,
                    "closed_lost",
                    stage="closed_lost",
                    probability=0,
                    is_closed=True,
                    is_won=False,
                    closed_at=self._now(),
                    loss_reason=self.rng.choice(["price", "competitor", "no_decision", "timing", "features"]),
                )
            ]
        idx = STAGES.index(opp.stage)
        if idx + 1 < len(STAGES):
            nxt = STAGES[idx + 1]
            return [self._touch(opp, "stage_changed", stage=nxt, probability=STAGE_PROB[nxt])]
        # ganho
        del self.s.open_opps[opp.opportunity_id]
        now = self._now()
        out = [
            self._touch(
                opp, "closed_won", stage="closed_won", probability=100, is_closed=True, is_won=True, closed_at=now
            )
        ]
        self.s.seq["order"] += 1
        order = m.Order(
            order_id=self._id(),
            order_number=f"PED-{now:%Y}-{self.s.seq['order']:07d}-{self.rng.randint(100, 999)}",
            account_id=opp.account_id,
            opportunity_id=opp.opportunity_id,
            status="booked",
            total_amount=opp.amount,
            currency=opp.currency,
            booked_at=now,
            created_at=now,
            updated_at=now,
        )
        self.s.open_orders[order.order_id] = order
        out.append(self._change(order, "created", "booked"))
        account = self.s.accounts.get(opp.account_id)
        if account and account.status != "customer":
            out.append(self._touch(account, "became_customer", status="customer"))
        return out

    def act_progress_order(self) -> list[Change]:
        if not self.s.open_orders:
            return []
        order = self.s.open_orders[self.rng.choice(list(self.s.open_orders))]
        if order.status == "booked":
            if self.rng.random() < 0.05:
                del self.s.open_orders[order.order_id]
                return [self._touch(order, "cancelled", status="cancelled")]
            return [self._touch(order, "activated", status="activated", activated_at=self._now())]
        del self.s.open_orders[order.order_id]
        return [self._touch(order, "invoiced", status="invoiced")]

    def act_log_activity(self) -> list[Change]:
        now = self._now()
        target = self._weighted({"opportunity": 0.45, "lead": 0.25, "case": 0.15, "account": 0.15})
        account_id = contact_id = None
        if target == "opportunity" and self.s.open_opps:
            obj = self.rng.choice(list(self.s.open_opps.values()))
            related_id, account_id, contact_id, owner = (
                obj.opportunity_id,
                obj.account_id,
                obj.primary_contact_id,
                obj.owner_id,
            )
        elif target == "lead" and self.s.open_leads:
            obj = self.rng.choice(list(self.s.open_leads.values()))
            related_id, owner = obj.lead_id, obj.owner_id
        elif target == "case" and self.s.open_cases:
            obj = self.rng.choice(list(self.s.open_cases.values()))
            related_id, account_id, contact_id, owner = obj.case_id, obj.account_id, obj.contact_id, obj.owner_id
        elif self.s.accounts:
            target = "account"
            obj = self.s.accounts[self.rng.choice(list(self.s.accounts))]
            related_id, account_id, owner = obj.account_id, obj.account_id, obj.owner_id
        else:
            return []
        a_type = self._weighted({"call": 0.3, "email": 0.35, "meeting": 0.15, "task": 0.15, "note": 0.05})
        activity = m.Activity(
            activity_id=self._id(),
            activity_type=a_type, # type: ignore
            subject=self.fake.sentence(nb_words=5).rstrip("."),
            related_entity=target,
            related_id=related_id,
            account_id=account_id,
            contact_id=contact_id,
            owner_id=owner,
            status="planned",
            due_at=now + timedelta(hours=self.rng.randint(1, 96)),
            created_at=now,
            updated_at=now,
        )
        self.s.planned_activities[activity.activity_id] = activity
        return [self._change(activity, "created", "created")]

    def act_complete_activity(self) -> list[Change]:
        if not self.s.planned_activities:
            return []
        act = self.s.planned_activities.pop(self.rng.choice(list(self.s.planned_activities)))
        if self.rng.random() < 0.1:
            return [self._touch(act, "cancelled", status="cancelled")]
        duration = {"call": (2, 45), "meeting": (15, 120), "email": (1, 10), "task": (5, 60), "note": (1, 5)}[
            act.activity_type
        ]
        return [
            self._touch(
                act,
                "completed",
                status="completed",
                completed_at=self._now(),
                duration_minutes=self.rng.randint(*duration),
                outcome=self.rng.choice(["positive", "neutral", "negative", "no_answer", "follow_up"]),
            )
        ]

    def act_open_case(self) -> list[Change]:
        customers = [a for a in self.s.accounts.values() if a.status == "customer"] or list(self.s.accounts.values())
        if not customers:
            return []
        account = self.rng.choice(customers)
        contacts = self.s.contacts_by_account.get(account.account_id) or [None]
        now = self._now()
        self.s.seq["case"] += 1
        category = self._weighted(
            {"technical": 0.4, "billing": 0.2, "onboarding": 0.15, "access": 0.15, "feature_request": 0.1}
        )
        case = m.Case(
            case_id=self._id(),
            case_number=f"CS-{self.s.seq['case']:08d}-{self.rng.randint(100, 999)}",
            account_id=account.account_id,
            contact_id=self.rng.choice(contacts),
            owner_id=self._pick_user("support_agent").user_id,
            subject=self.fake.sentence(nb_words=6).rstrip("."),
            description=self.fake.paragraph(nb_sentences=3),
            category=category, # type: ignore
            priority=self._weighted({"low": 0.3, "medium": 0.4, "high": 0.22, "urgent": 0.08}), # type: ignore
            status="new",
            channel=self._weighted({"email": 0.35, "chat": 0.3, "portal": 0.2, "phone": 0.15}), # type: ignore
            opened_at=now,
            created_at=now,
            updated_at=now,
        )
        self.s.open_cases[case.case_id] = case
        return [self._change(case, "created", "opened")]

    def act_progress_case(self) -> list[Change]:
        if not self.s.open_cases:
            return []
        case = self.s.open_cases[self.rng.choice(list(self.s.open_cases))]
        now = self._now()
        if case.status == "new":
            return [self._touch(case, "first_response", status="in_progress", first_response_at=now)]
        if case.status == "in_progress":
            if self.rng.random() < 0.3:
                return [self._touch(case, "waiting_customer", status="waiting_customer")]
            return [self._touch(case, "resolved", status="resolved", resolved_at=now)]
        if case.status == "waiting_customer":
            return [self._touch(case, "customer_replied", status="in_progress")]
        del self.s.open_cases[case.case_id]
        csat = self.rng.choices([1, 2, 3, 4, 5], weights=[5, 7, 15, 35, 38])[0] if self.rng.random() < 0.6 else None
        return [self._touch(case, "closed", status="closed", closed_at=now, csat_score=csat)]

    def act_campaign_lifecycle(self) -> list[Change]:
        today = self._now().date()
        out: list[Change] = []
        for c in list(self.s.campaigns.values()):
            if c.status == "planned" and c.start_date <= today:
                out.append(self._touch(c, "activated", status="active"))
            elif c.status == "active" and c.end_date <= today:
                spent = money(float(c.budget) * self.rng.uniform(0.6, 1.1))
                out.append(self._touch(c, "completed", status="completed", actual_cost=spent))
                del self.s.campaigns[c.campaign_id]
        if (
            sum(
                c.status in ("planned", "active")
                for c in self.s.campaigns.values()
            )
            < 3
            or self.rng.random() < 0.3
        ):
            out.extend(self.new_campaign())
        return out

    def act_campaign_engagement(self) -> list[Change]:
        active = [c for c in self.s.campaigns.values() if c.status == "active"]
        if not active or not self.s.contacts:
            return []
        campaign = self.rng.choice(active)
        now = self._now()
        out = []
        for contact_id in self.rng.sample(list(self.s.contacts), k=min(len(self.s.contacts), self.rng.randint(1, 5))):
            status = self._weighted(
                {"sent": 0.4, "opened": 0.3, "clicked": 0.15, "responded": 0.1, "unsubscribed": 0.05}
            )
            member = m.CampaignMember(
                campaign_member_id=self._id(),
                campaign_id=campaign.campaign_id,
                contact_id=contact_id,
                status=status, # type: ignore
                responded_at=now if status == "responded" else None,
                created_at=now,
                updated_at=now,
            )
            out.append(self._change(member, "created", "created"))
        spent = money(float(campaign.actual_cost) + float(campaign.budget) * self.rng.uniform(0.001, 0.01))
        out.append(self._touch(campaign, "cost_updated", actual_cost=min(spent, money(float(campaign.budget) * 1.2))))
        return out

    def act_update_account(self) -> list[Change]:
        if not self.s.accounts:
            return []
        account = self.s.accounts[self.rng.choice(list(self.s.accounts))]
        if account.status == "customer" and self.rng.random() < 0.08:
            return [self._touch(account, "churned", status="churned")]
        growth = self.rng.uniform(0.95, 1.15)
        return [
            self._touch(
                account,
                "updated",
                employee_count=max(1, int(account.employee_count * growth)),
                annual_revenue=money(float(account.annual_revenue) * growth),
            )
        ]

    # ------------------------------------------------------------ restore
    def restore(self, rows: dict[str, Iterable[BaseModel]]) -> None:
        """Reconstrói o estado em memória a partir do OLTP (ver sinks.load_state)."""
        s = self.s
        for t in rows.get("team", []):
            s.teams[t.team_id] = t # type: ignore
        for u in rows.get("user", []):
            s.users[u.user_id] = u # type: ignore
        for a in rows.get("account", []):
            s.accounts[a.account_id] = a # type: ignore
        for c in rows.get("contact", []):
            s.contacts[c.contact_id] = c # type: ignore
            s.contacts_by_account.setdefault(c.account_id, []).append(c.contact_id) # type: ignore
        for p in rows.get("product", []):
            s.products[p.product_id] = p # type: ignore
        for c in rows.get("campaign", []):
            if c.status in ("planned", "active"): # type: ignore
                s.campaigns[c.campaign_id] = c # type: ignore
        for lead in rows.get("lead", []):
            if lead.status in ("new", "contacted", "qualified"): # type: ignore
                s.open_leads[lead.lead_id] = lead # type: ignore
        for o in rows.get("opportunity", []):
            if not o.is_closed: # type: ignore
                s.open_opps[o.opportunity_id] = o # type: ignore
        for o in rows.get("order", []):
            if o.status in ("booked", "activated"): # type: ignore
                s.open_orders[o.order_id] = o # type: ignore
        for c in rows.get("case", []):
            if c.status != "closed": # type: ignore
                s.open_cases[c.case_id] = c # type: ignore
        for a in rows.get("activity", []):
            if a.status == "planned": # type: ignore
                s.planned_activities[a.activity_id] = a # type: ignore
        s.seq["order"] = len(rows.get("order", [])) # type: ignore
        s.seq["case"] = len(rows.get("case", [])) # type: ignore
