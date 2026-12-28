import json

import pytest

from dag_dispatcher import audit, handler


class FakeConn:
    closed = False

    def __init__(self):
        self.rows = []

    def execute(self, sql, row):
        self.rows.append(row)


def test_noop_without_dsn(monkeypatch):
    monkeypatch.delenv("AUDIT_PG_DSN", raising=False)
    audit.record({"event": "a.b.c"}, None, None, 1, None)  # não deve conectar


def test_records_success_and_error(monkeypatch):
    fake = FakeConn()
    monkeypatch.setenv("AUDIT_PG_DSN", "postgresql://x")
    monkeypatch.setattr(audit, "_connection", lambda: fake)
    monkeypatch.setattr(handler, "dispatch", lambda e: {"status": "dispatched", "correlation_id": "c1",
                                                         "triggered": [{"dag_id": "d", "dag_run_id": "r"}]})
    event = {"event": "crm.landing.events_loaded", "source": {"dag_id": "s", "run_id": "1"}, "payload": {"rows": 3}}
    handler.handler(event)
    row = fake.rows[-1]
    assert row["status"] == "dispatched" and row["correlation_id"] == "c1"
    assert json.loads(row["payload"]) == {"rows": 3} and json.loads(row["triggered"])[0]["dag_id"] == "d"

    def boom(e):
        raise handler.DispatchError("sem rota")

    monkeypatch.setattr(handler, "dispatch", boom)
    with pytest.raises(handler.DispatchError):
        handler.handler(event)
    assert fake.rows[-1]["status"] == "error" and "sem rota" in fake.rows[-1]["error"]


def test_audit_failure_does_not_break_dispatch(monkeypatch):
    monkeypatch.setenv("AUDIT_PG_DSN", "postgresql://x")

    def broken():
        raise RuntimeError("db fora")

    monkeypatch.setattr(audit, "_connection", broken)
    monkeypatch.setattr(handler, "dispatch", lambda e: {"status": "no_route", "triggered": []})
    assert handler.handler({"event": "crm.catalog.updated"})["status"] == "no_route"
