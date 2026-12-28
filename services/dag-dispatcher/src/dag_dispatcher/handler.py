"""dag-dispatcher: serviço (handler estilo AWS Lambda) que encadeia DAGs do Airflow por eventos.

Entrada (contracts/orchestration/dag-dispatch-event.v1.schema.yaml):
    {"event": "crm.landing.events_loaded",
     "source": {"dag_id": "...", "run_id": "...", "task_id": "..."},
     "correlation_id": "uuid",            # opcional; propagado por toda a cadeia
     "payload": {...}}                    # repassado à DAG de destino em dag_run.conf.payload

Saída:
    {"status": "dispatched" | "no_route", "event": ..., "correlation_id": ...,
     "triggered": [{"dag_id": ..., "dag_run_id": ..., "created": true|false}]}

Para cada destino em routes.yaml faz POST /api/v2/dags/{dag_id}/dagRuns com
conf = {"trigger": {...metadados...}, "payload": {...}}. O dag_run_id é determinístico
(evento + execução de origem): reexecuções da task de origem não duplicam a DAG seguinte.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
import uuid
from datetime import UTC, datetime
from pathlib import Path

import yaml

log = logging.getLogger()
log.setLevel(logging.INFO)

# routes.yaml é empacotado com o handler; ROUTES_FILE permite sobrescrever (ex.: montar outra coreografia)
ROUTES_FILE = Path(os.getenv("ROUTES_FILE", Path(__file__).with_name("routes.yaml")))
AIRFLOW_API_URL = os.getenv("AIRFLOW_API_URL", "http://airflow-apiserver:8080").rstrip("/")
EVENT_RE = re.compile(r"^[a-z0-9_]+(\.[a-z0-9_]+){2,}$")


class DispatchError(Exception):
    pass


def load_routes(path: Path = ROUTES_FILE) -> dict[str, list[str]]:
    routes = yaml.safe_load(path.read_text())["routes"]
    return {r["event"]: list(r.get("targets") or []) for r in routes}


def validate(event: dict) -> None:
    if not isinstance(event, dict):
        raise DispatchError("evento deve ser um objeto JSON")
    if not EVENT_RE.match(str(event.get("event", ""))):
        raise DispatchError("campo 'event' ausente ou fora do padrão <dominio>.<area>.<acao>")
    source = event.get("source")
    if not isinstance(source, dict) or not source.get("dag_id") or not source.get("run_id"):
        raise DispatchError("campo 'source' precisa de dag_id e run_id")
    if not isinstance(event.get("payload", {}), dict):
        raise DispatchError("campo 'payload' deve ser um objeto")


def dag_run_id(event: dict) -> str:
    raw = f"{event['event']}__{event['source']['dag_id']}__{event['source']['run_id']}"
    return "dispatch__" + re.sub(r"[^A-Za-z0-9_.:+-]", "_", raw)[:230]


class Airflow:
    def __init__(self, base_url: str = AIRFLOW_API_URL) -> None:
        self.base = base_url
        self._token: str | None = None

    def _http(self, method: str, path: str, body: dict | None = None, auth: bool = True):
        req = urllib.request.Request(self.base + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None)
        req.add_header("Content-Type", "application/json")
        if auth:
            req.add_header("Authorization", f"Bearer {self.token()}")
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"{}")

    def token(self) -> str:
        if self._token is None:
            user, password = os.getenv("AIRFLOW_API_USERNAME"), os.getenv("AIRFLOW_API_PASSWORD")
            if user and password:
                _, data = self._http("POST", "/auth/token", {"username": user, "password": password}, auth=False)
            else:  # SimpleAuthManager em modo all_admins (ambiente local)
                _, data = self._http("GET", "/auth/token", auth=False)
            self._token = data["access_token"]
        return self._token # type: ignore

    def trigger(self, dag_id: str, run_id: str, conf: dict) -> bool:
        """Dispara a DAG; retorna False se o dag_run_id já existia (idempotência)."""
        body = {"dag_run_id": run_id, "logical_date": None, "conf": conf,
                "note": f"disparada por {conf['trigger']['event']}"}
        try:
            self._http("POST", f"/api/v2/dags/{dag_id}/dagRuns", body)
            return True
        except urllib.error.HTTPError as exc:
            if exc.code == 409:
                return False
            raise DispatchError(f"Airflow {exc.code} ao disparar {dag_id}: {exc.read().decode()[:500]}") from exc


def dispatch(event: dict, airflow: Airflow | None = None, routes: dict[str, list[str]] | None = None) -> dict:
    validate(event)
    routes = load_routes() if routes is None else routes
    if event["event"] not in routes:
        raise DispatchError(f"evento sem rota em routes.yaml: {event['event']}")
    correlation_id = event.get("correlation_id") or str(uuid.uuid4())
    targets = routes[event["event"]]
    result = {"status": "dispatched" if targets else "no_route", "event": event["event"],
              "correlation_id": correlation_id, "triggered": []}
    if not targets:
        return result
    airflow = airflow or Airflow()
    run_id = dag_run_id(event)
    conf = {
        "trigger": {
            "event": event["event"],
            "source": event["source"],
            "correlation_id": correlation_id,
            "dispatched_at": datetime.now(UTC).isoformat(),
            "dispatcher": "dag-dispatcher",
        },
        "payload": event.get("payload", {}),
    }
    for dag_id in targets:
        created = airflow.trigger(dag_id, run_id, conf)
        result["triggered"].append({"dag_id": dag_id, "dag_run_id": run_id, "created": created})
        log.info(json.dumps({"msg": "dag disparada" if created else "dag já disparada", "dag_id": dag_id,
                             "dag_run_id": run_id, "event": event["event"], "correlation_id": correlation_id}))
    return result


def handler(event, context=None):
    """Entrypoint AWS Lambda. Erros de validação/roteamento sobem como exceção (errorType no RIE)."""
    from dag_dispatcher import audit

    request_id = getattr(context, "aws_request_id", None)
    log.info(json.dumps({"msg": "evento recebido", "event": event.get("event") if isinstance(event, dict) else None,
                         "request_id": request_id}))
    started = time.monotonic()
    result, error = None, None
    try:
        result = dispatch(event)
        return result
    except Exception as exc:
        error = exc
        raise
    finally:
        audit.record(event, result, error, int((time.monotonic() - started) * 1000), request_id)
