from collections import Counter
from datetime import UTC, datetime

import orjson  # type: ignore

from crm_synth.clock import Clock  # type: ignore
from crm_synth.events import to_envelope  # type: ignore
from crm_synth.registry import BY_NAME, ENTITIES  # type: ignore
from crm_synth.sinks import JsonlSink  # type: ignore
from crm_synth.world import CrmWorld  # type: ignore

START = datetime(2026, 1, 1, tzinfo=UTC)


def run_world(actions: int = 3000):
    clock = Clock(start=START)
    world = CrmWorld(clock, seed=7)
    changes = world.bootstrap("xs")
    for _ in range(actions):
        clock.advance(1700)
        changes.extend(world.step())
    return changes


def test_every_entity_type_is_produced():
    names = Counter(c.spec.name for c in run_world())
    assert set(names) == {s.name for s in ENTITIES}


def test_referential_integrity_in_emission_order():
    """Toda FK aponta para uma entidade emitida ANTES (o que o OLTP e o CDC exigem)."""
    fks = {
        "team_id": "team",
        "account_id": "account",
        "contact_id": "contact",
        "owner_id": "user",
        "product_id": "product",
        "campaign_id": "campaign",
        "opportunity_id": "opportunity",
        "lead_id": "lead",
        "primary_contact_id": "contact",
        "converted_account_id": "account",
        "converted_contact_id": "contact",
        "converted_opportunity_id": "opportunity",
    }
    seen: dict[str, set] = {s.name: set() for s in ENTITIES}
    for ch in run_world():
        spec = ch.spec
        for field, target in fks.items():
            # sourcery skip: no-conditionals-in-tests
            if field == spec.pk or not hasattr(ch.entity, field):
                continue
            value = getattr(ch.entity, field)
            # sourcery skip: no-conditionals-in-tests
            if value is not None:
                assert value in seen[target], f"{spec.name}.{field} -> {target} ausente"
        seen[spec.name].add(getattr(ch.entity, spec.pk))


def test_envelope_is_cloudevent_with_full_snapshot():
    ch = next(c for c in run_world(500) if c.spec.name == "opportunity" and c.action == "stage_changed")
    env = to_envelope(ch)
    assert env["specversion"] == "1.0"
    assert env["type"] == "crm.sales.opportunity.stage_changed"
    assert env["subject"] == env["data"]["opportunity_id"]
    BY_NAME["opportunity"].model.model_validate(env["data"])


def test_jsonl_sink(tmp_path):
    sink = JsonlSink(tmp_path)
    sink.write(run_world(200))
    sink.close()
    files = list(tmp_path.glob("crm.*.v1.jsonl"))
    assert files
    first = orjson.loads(files[0].read_text().splitlines()[0])
    assert first["dataschema"].startswith("urn:crm:events:")


def test_seed_is_deterministic():
    a = [to_envelope(c)["data"] for c in run_world(300)]
    b = [to_envelope(c)["data"] for c in run_world(300)]
    assert a == b
