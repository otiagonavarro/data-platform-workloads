"""Catálogo | ingestões do OpenMetadata (metadados, lineage dbt, pipelines, tópicos, contratos).

- Disparada pelo λ dag-dispatcher (evento crm.lakehouse.transformed): escopo `lakehouse`, só Trino, dbt e contratos.
- Agendada diariamente (03:00 UTC) ou manual: escopo completo (também Postgres, Redpanda, Airflow e Airbyte).
Ao final publica `crm.catalog.updated` (fim da cadeia). Requer o perfil `catalog` e OM_INGESTION_BOT_TOKEN no .env.
"""

from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag, get_current_context, task
from airflow.timetables.trigger import CronTriggerTimetable

# caminho relativo a catalog/openmetadata/ingestion (agrupado por tipo de serviço do OpenMetadata)
# O supervisor de tarefas do Airflow 3 define SQL_ALCHEMY_CONN=airflow-db-not-allowed:/// e o Airflow embutido no
# venv do OpenMetadata (extra [airflow]) falha ao importar com essa URL. Passamos uma URL válida só para o `metadata`.
OM_ENV = (
    'AIRFLOW__DATABASE__SQL_ALCHEMY_CONN="postgresql+psycopg2://airflow:$AIRFLOW_DB_PASSWORD@postgres:5432/airflow" '
)
METADATA = OM_ENV + "/opt/venvs/openmetadata/bin/metadata ingest -c /opt/openmetadata/ingestion/{}.yaml"
# data contracts (ODCS) e data products (ODPS) versionados em catalog/openmetadata
CONTRACTS = "/opt/venvs/openmetadata/bin/python /opt/openmetadata/scripts/contracts.py apply"


@dag(
    dag_id="catalog_openmetadata_ingestion",
    schedule=CronTriggerTimetable("0 3 * * *", timezone="UTC"),  # + disparos do dag-dispatcher
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=5)},
    tags=["catalog", "openmetadata"],
    doc_md=__doc__,
)
def catalog_openmetadata_ingestion():
    def ingest(workflow: str) -> BashOperator:
        return BashOperator(task_id=f"om_{workflow.rsplit('/', 1)[-1]}", bash_command=METADATA.format(workflow))

    @task.short_circuit
    def full_scope() -> bool:
        """Disparo do dispatcher (lakehouse mudou) não reingere serviços que mudam pouco."""
        from common.dispatch import incoming

        trigger, payload = incoming(get_current_context())
        print(f"evento={trigger.get('event')} modelos={len(payload.get('models', []))}")
        return not trigger

    scope = full_scope()
    for workflow in ("database/postgres_crm", "messaging/redpanda_crm", "pipeline/airflow", "pipeline/airbyte"):
        scope.set_downstream(ingest(workflow))
    trino = ingest("database/trino_lakehouse")
    dbt = ingest("database/dbt_lakehouse")  # lineage/testes dbt dependem das tabelas Trino já catalogadas
    trino.set_downstream(dbt)
    # contratos precisam das tabelas já catalogadas; depois do dbt para não serem sobrescritos por descrições
    contracts = BashOperator(task_id="om_data_contracts_and_products", bash_command=CONTRACTS)
    dbt.set_downstream(contracts)

    @task
    def publish_catalog_updated() -> dict:
        from common.dispatch import incoming, publish

        context = get_current_context()
        trigger, payload = incoming(context)
        return publish("crm.catalog.updated", {"source": "lakehouse", "scope": "lakehouse" if trigger else "full",
                                               "models": payload.get("models", [])}, context)

    contracts.set_downstream(publish_catalog_updated())


catalog_openmetadata_ingestion()
