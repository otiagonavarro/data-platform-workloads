"""Publicação de eventos de pipeline no λ dag-dispatcher (services/dag-dispatcher).

As DAGs não conhecem a próxima DAG: publicam um evento com payload e o dispatcher, a partir de
routes.yaml, dispara as DAGs de destino com conf = {"trigger": {...}, "payload": {...}}.
Contrato: contracts/orchestration/dag-dispatch-event.v1.schema.yaml
"""

from __future__ import annotations

import json
import logging
import os
import urllib.request
import uuid

log = logging.getLogger(__name__)

DISPATCHER_URL = os.getenv(
    "LAMBDA_DAG_DISPATCHER_URL", "http://dag-dispatcher:8080/2015-03-31/functions/function/invocations"
)


def incoming(context) -> tuple[dict, dict]:
    """(trigger, payload) recebidos do dispatcher; vazios em execuções agendadas/manuais."""
    conf = context["dag_run"].conf or {}
    return conf.get("trigger") or {}, conf.get("payload") or {}


def publish(event: str, payload: dict, context) -> dict:
    ti = context["ti"]
    trigger, _ = incoming(context)
    correlation_id = trigger.get("correlation_id") or str(uuid.uuid5(uuid.NAMESPACE_URL, f"{ti.dag_id}/{ti.run_id}"))
    body = {
        "event": event,
        "source": {"dag_id": ti.dag_id, "run_id": ti.run_id, "task_id": ti.task_id},
        "correlation_id": correlation_id,
        "payload": payload,
    }
    req = urllib.request.Request(DISPATCHER_URL, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read() or b"{}")
    if "errorType" in result:  # erro da função (formato do runtime Lambda)
        raise RuntimeError(f"dag-dispatcher: {result.get('errorType')}: {result.get('errorMessage')}")
    log.info("evento %s publicado: %s", event, json.dumps(result))
    return result
