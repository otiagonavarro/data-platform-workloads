"""Source-aligned + consumer-aligned do CRM (dbt-trino sobre Iceberg).

Dois modos, decididos pelo dag_run.conf:
  incremental (λ dag-dispatcher, eventos crm.landing.*) — reage a cada landing, só no que ela alterou:
    payload.source = crm_events -> dbt build --select tag:events+   (log de eventos e dependentes)
    payload.source = crm_cdc    -> dbt build --select tag:cdc+      (estado via CDC e dependentes)
  full (agendado de hora em hora, ou manual sem conf) -> source_aligned+ (tudo), o que inclui os testes
    que cruzam as duas origens, como a reconciliação CDC x eventos.
Ao final publica `crm.lakehouse.transformed` com o modo e os modelos construídos (dispara o catálogo).
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag, get_current_context, task
from airflow.timetables.trigger import CronTriggerTimetable
from common.assets import CONSUMER_ALIGNED_CRM, SOURCE_ALIGNED_CRM

DBT = "cd $DBT_PROJECT_DIR && /opt/venvs/dbt/bin/dbt"
SELECTORS = {"crm_events": "tag:events+", "crm_cdc": "tag:cdc+"}
FULL_SELECTOR = "source_aligned+"


@dag(
    dag_id="lakehouse_crm_transform",
    # full de hora em hora (:45, fora dos horários das landings); incrementais chegam pelo dag-dispatcher
    schedule=CronTriggerTimetable("45 * * * *", timezone="UTC"),
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=2)},
    tags=["dbt", "crm", "source_aligned", "consumer_aligned"],
    doc_md=__doc__,
)
def lakehouse_crm_transform():
    @task
    def plan() -> str:
        from common.dispatch import incoming

        trigger, payload = incoming(get_current_context())
        selector = SELECTORS.get(payload.get("source"), FULL_SELECTOR) # type: ignore
        mode = "incremental" if trigger else "full"
        print(f"modo={mode} evento={trigger.get('event')} correlation_id={trigger.get('correlation_id')} "
              f"payload={json.dumps(payload)} -> --select {selector}")
        return selector

    selector = plan()
    build = BashOperator(
        task_id="dbt_build",
        bash_command=(DBT + " build --select '{{ ti.xcom_pull(task_ids=\"plan\") }}' --indirect-selection cautious"),
        outlets=[SOURCE_ALIGNED_CRM, CONSUMER_ALIGNED_CRM],
    )

    @task
    def summarize(selected: str) -> dict:
        """Lê run_results.json do build (antes do docs generate sobrescrever)."""
        results = json.loads((Path(os.environ["DBT_PROJECT_DIR"]) / "target" / "run_results.json").read_text())
        models, tests = [], {"pass": 0, "warn": 0, "fail": 0, "error": 0}
        for r in results["results"]:
            kind = r["unique_id"].split(".")[0]
            if kind == "model" and r["status"] == "success":
                models.append(r["unique_id"].split(".")[-1])
            elif kind == "test":
                tests[r["status"]] = tests.get(r["status"], 0) + 1
        mode = "full" if selected == FULL_SELECTOR else "incremental"
        return {"source": "lakehouse", "mode": mode, "selector": selected, "models": sorted(models), "tests": tests}

    # manifest/catalog/run_results alimentam lineage e testes no OpenMetadata
    docs = BashOperator(task_id="dbt_docs_generate", bash_command=f"{DBT} docs generate")

    @task
    def publish_transformed(summary: dict) -> dict:
        from common.dispatch import incoming, publish

        context = get_current_context()
        _, upstream = incoming(context)
        return publish("crm.lakehouse.transformed", {**summary, "upstream_source": upstream.get("source")}, context)

    summary = summarize(selector) # type: ignore
    selector.set_downstream(build)
    build.set_downstream(summary)
    summary.set_downstream(docs)
    docs.set_downstream(publish_transformed(summary)) # type: ignore


lakehouse_crm_transform()
