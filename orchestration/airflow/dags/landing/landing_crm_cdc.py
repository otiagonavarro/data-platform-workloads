"""Landing | CDC do Postgres do CRM via Airbyte -> Iceberg (landing.crm_cdc__*).

A conexão Airbyte (crm_cdc_to_landing) é criada por `make airbyte-setup`; o id fica
na variável AIRBYTE_CRM_CONNECTION_ID (env AIRFLOW_VAR_AIRBYTE_CRM_CONNECTION_ID).
Ao final publica `crm.landing.cdc_synced` no λ dag-dispatcher (dispara lakehouse_crm_transform).
"""

from datetime import datetime, timedelta

from airflow.providers.airbyte.operators.airbyte import AirbyteTriggerSyncOperator  # type: ignore
from airflow.sdk import dag, get_current_context, task
from common.assets import LANDING_CRM_CDC


@dag(
    dag_id="landing_crm_cdc",
    schedule="*/30 * * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=2)},
    tags=["landing", "crm", "cdc", "airbyte"],
    doc_md=__doc__,
)
def landing_crm_cdc():
    sync = AirbyteTriggerSyncOperator(
        task_id="airbyte_sync_crm_cdc",
        airbyte_conn_id="airbyte_default",
        connection_id="{{ var.value.AIRBYTE_CRM_CONNECTION_ID }}",
        asynchronous=False,
        timeout=3600,
        wait_seconds=10,
        outlets=[LANDING_CRM_CDC],
    )

    @task
    def publish_cdc_synced(job_id) -> dict:
        from airflow.sdk import Variable
        from common.dispatch import publish

        payload = {"source": "crm_cdc", "airbyte_job_id": job_id,
                   "airbyte_connection_id": Variable.get("AIRBYTE_CRM_CONNECTION_ID", default=None)}
        return publish("crm.landing.cdc_synced", payload, get_current_context())

    publish_cdc_synced(sync.output)


landing_crm_cdc()
