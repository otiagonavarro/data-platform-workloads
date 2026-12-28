import io
import json
import urllib.error
from pathlib import Path

import pytest
import yaml

from dag_dispatcher import handler as app

ROOT = Path(__file__).parents[3]
SCHEMA = ROOT / "contracts" / "orchestration" / "dag-dispatch-event.v1.schema.yaml"


class FakeAirflow:
    def __init__(self, existing=()):
        self.calls, self.existing = [], set(existing)

    def trigger(self, dag_id, run_id, conf):
        self.calls.append((dag_id, run_id, conf))
        return (dag_id, run_id) not in self.existing


EVENT = {"event": "crm.landing.events_loaded", "source": {"dag_id": "landing_crm_events", "run_id": "manual__1"},
         "payload": {"source": "crm_events", "rows": 10}}


def test_routes_file_targets_existing_dags():
    dags_dir = ROOT / "orchestration" / "airflow" / "dags"
    dag_ids = {p.stem for p in dags_dir.rglob("*.py") if p.parent.name != "common"}
    for event, targets in app.load_routes().items():
        assert app.EVENT_RE.match(event)
        assert set(targets) <= dag_ids, f"{event} aponta para DAG inexistente"


def test_dispatch_passes_payload_and_trigger_metadata():
    fake = FakeAirflow()
    out = app.dispatch(dict(EVENT, correlation_id="abc"), airflow=fake)
    assert out["status"] == "dispatched" and out["correlation_id"] == "abc"
    dag_id, run_id, conf = fake.calls[0]
    assert dag_id == "lakehouse_crm_transform"
    assert conf["payload"] == EVENT["payload"]
    assert conf["trigger"]["source"]["dag_id"] == "landing_crm_events"
    assert run_id == app.dag_run_id(EVENT)


def test_dispatch_is_idempotent_by_source_run():
    fake = FakeAirflow(existing={("lakehouse_crm_transform", app.dag_run_id(EVENT))})
    out = app.dispatch(EVENT, airflow=fake)
    assert out["triggered"][0]["created"] is False


def test_end_of_chain_has_no_targets():
    out = app.dispatch(dict(EVENT, event="crm.catalog.updated"), airflow=FakeAirflow())
    assert out["status"] == "no_route" and out["triggered"] == []


@pytest.mark.parametrize("bad", [{}, {"event": "x", "source": {}}, dict(EVENT, event="crm.unknown.event")])
def test_invalid_or_unrouted_events_raise(bad):
    with pytest.raises(app.DispatchError):
        app.dispatch(bad, airflow=FakeAirflow())


def test_event_matches_published_contract():
    jsonschema = pytest.importorskip("jsonschema")
    schema = yaml.safe_load(SCHEMA.read_text())
    jsonschema.validate(dict(EVENT, correlation_id="abc"), schema)


def test_conflict_409_means_already_dispatched(monkeypatch):
    def fake_urlopen(req, timeout):
        if req.full_url.endswith("/auth/token"):
            return io.BytesIO(json.dumps({"access_token": "t"}).encode())
        raise urllib.error.HTTPError(req.full_url, 409, "conflict", {}, io.BytesIO(b"{}"))

    class Resp(io.BytesIO):
        status = 200
        def __enter__(self): return self
        def __exit__(self, *a): return False

    monkeypatch.setattr(app.urllib.request, "urlopen",
                        lambda req, timeout: Resp(fake_urlopen(req, timeout).getvalue()))
    assert app.Airflow("http://x").trigger("d", "r", {"trigger": {"event": "e"}}) is False
