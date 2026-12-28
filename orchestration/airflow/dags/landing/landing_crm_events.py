"""Landing | eventos de domínio do CRM: Redpanda -> Iceberg (landing.crm_events__*).

Ao final publica `crm.landing.events_loaded` no λ dag-dispatcher (dispara lakehouse_crm_transform).
"""

from datetime import datetime, timedelta
from typing import cast  # noqa: F401

from airflow.sdk import dag, get_current_context, task
from common.assets import LANDING_CRM_EVENTS


@dag(
    dag_id="landing_crm_events",
    schedule="*/10 * * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    tags=["landing", "crm", "events", "redpanda"],
    doc_md=__doc__,
)
def landing_crm_events():
    @task(outlets=[LANDING_CRM_EVENTS])
    def ingest() -> dict[str, int]:
        from common.landing import ingest_kafka_to_landing

        return ingest_kafka_to_landing()

    @task
    def publish_events_loaded(stats: dict[str, int]) -> dict:
        from common.dispatch import publish
        from common.landing import table_name_for

        rows = sum(stats.values())
        if not rows:
            return {"status": "skipped", "reason": "sem mensagens novas"}
        payload = {"source": "crm_events", "rows": rows,
                   "tables": {f"landing.{table_name_for(t)}": n for t, n in stats.items()}}
        return publish("crm.landing.events_loaded", payload, get_current_context())

    publish_events_loaded(ingest()) # type: ignore


landing_crm_events()
