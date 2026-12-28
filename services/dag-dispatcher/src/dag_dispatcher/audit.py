"""Auditoria das invocações em Postgres (platform_ops.dispatch.events), lida pelo dashboard do Grafana.

Opcional: sem AUDIT_PG_DSN não grava nada. Falhas de gravação vão só para o log — nunca
impedem o disparo das DAGs.
"""

from __future__ import annotations

import json
import logging
import os

log = logging.getLogger()

_conn = None  # reaproveitada entre invocações "quentes", como em uma Lambda real

INSERT = """
INSERT INTO dispatch.events (request_id, event, correlation_id, source_dag_id, source_run_id, source_task_id,
                             payload, status, triggered, error, duration_ms)
VALUES (%(request_id)s, %(event)s, %(correlation_id)s, %(source_dag_id)s, %(source_run_id)s, %(source_task_id)s,
        %(payload)s::jsonb, %(status)s, %(triggered)s::jsonb, %(error)s, %(duration_ms)s)
"""


def _connection():
    global _conn
    import psycopg  # type: ignore

    if _conn is None or _conn.closed:
        _conn = psycopg.connect(os.environ["AUDIT_PG_DSN"], autocommit=True, connect_timeout=5)
    return _conn


def record(event: dict, result: dict | None, error: Exception | None, duration_ms: int,
           request_id: str | None) -> None:
    if not os.getenv("AUDIT_PG_DSN"):
        return
    event = event if isinstance(event, dict) else {"raw": event}
    source = event.get("source") if isinstance(event.get("source"), dict) else {}
    row = {
        "request_id": request_id,
        "event": event.get("event"),
        "correlation_id": (result or {}).get("correlation_id") or event.get("correlation_id"),
        "source_dag_id": source.get("dag_id"), # type: ignore
        "source_run_id": source.get("run_id"), # type: ignore
        "source_task_id": source.get("task_id"), # type: ignore
        "payload": json.dumps(event.get("payload")),
        "status": "error" if error else (result or {}).get("status", "error"),
        "triggered": json.dumps((result or {}).get("triggered", [])),
        "error": f"{type(error).__name__}: {error}" if error else None,
        "duration_ms": duration_ms,
    }
    global _conn
    try:
        _connection().execute(INSERT, row)
    except Exception as exc:  # noqa: BLE001 - auditoria nunca derruba o dispatch
        _conn = None
        log.warning(json.dumps({"msg": "falha ao gravar auditoria", "error": str(exc)[:300]}))
