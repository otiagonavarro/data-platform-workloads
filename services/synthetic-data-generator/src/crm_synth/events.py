"""Eventos de domínio e envelope CloudEvents 1.0."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Generic, Literal, TypeVar
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from crm_synth.registry import spec_for

Operation = Literal["created", "updated", "deleted"]
T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class Change:
    """Uma mudança de estado de uma entidade + a ação de negócio que a causou."""

    entity: BaseModel
    operation: Operation
    action: str  # ex.: created, stage_changed, converted, resolved
    at: datetime

    @property
    def spec(self):
        return spec_for(self.entity)

    @property
    def key(self) -> str:
        return str(getattr(self.entity, self.spec.pk))


class Envelope(BaseModel, Generic[T]):
    """Envelope CloudEvents 1.0 com extensões do CRM."""

    specversion: Literal["1.0"] = "1.0"
    id: UUID = Field(default_factory=uuid4)
    source: str = "urn:crm:crm-synth"
    type: str = Field(description="crm.<domain>.<entity>.<action>")
    subject: str = Field(description="Chave primária da entidade")
    time: datetime
    datacontenttype: Literal["application/json"] = "application/json"
    dataschema: str
    domain: str
    entity: str
    operation: Operation
    data: T


def to_envelope(change: Change) -> dict[str, Any]:
    spec = change.spec
    env = Envelope[spec.model](
        type=f"crm.{spec.domain}.{spec.name}.{change.action}",
        subject=change.key,
        time=change.at,
        dataschema=spec.schema_id,
        domain=spec.domain,
        entity=spec.name,
        operation=change.operation,
        data=change.entity,
    )
    return env.model_dump(mode="json")
