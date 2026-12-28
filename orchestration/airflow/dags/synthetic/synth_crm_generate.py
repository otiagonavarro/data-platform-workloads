"""Dados sintéticos | crm-synth: rajadas de ações de negócio no OLTP do CRM.

Cada execução roda `crm-synth stream --sink postgres` por `duration_seconds` a `rate` ações/s:
o gerador retoma o estado do OLTP, grava as mudanças em crm.* e no transactional outbox (crm.outbox)
na mesma transação, e o CDC do Airbyte passa a ver as mudanças. Em seguida o outbox é publicado no Redpanda
(`relay --once`) e a DAG publica `crm.synth.generated` no λ dag-dispatcher (dispara landing_crm_events).

Parâmetros (Trigger DAG w/ config): rate, duration_seconds, seed.
Não rode junto com o container contínuo crm-synth-stream (perfil synth-stream): dois geradores
com estado em memória divergente produzem transições inconsistentes. Por isso max_active_runs=1.
"""

from datetime import datetime, timedelta

from airflow.sdk import Param, dag, get_current_context, task


@dag(
    dag_id="synth_crm_generate",
    schedule="*/5 * * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    dagrun_timeout=timedelta(minutes=70),
    default_args={"retries": 1, "retry_delay": timedelta(minutes=1)},
    params={
        "rate": Param(3, type="number", minimum=0.1, maximum=50, description="Ações de negócio por segundo"),
        "duration_seconds": Param(240, type="integer", minimum=10, maximum=3600,
                                  description="Duração da rajada (padrão < intervalo do agendamento)"),
        "seed": Param(None, type=["null", "integer"], description="Semente (reprodutibilidade)"),
    },
    tags=["synthetic", "crm", "oltp", "producer"],
    doc_md=__doc__,
)
def synth_crm_generate():
    @task(execution_timeout=timedelta(minutes=65))
    def generate() -> dict:
        import os
        import subprocess

        import psycopg2  # type: ignore
        from common.synth import crm_pg_dsn, parse_count, stream_command

        params = get_current_context()["params"]
        dsn = crm_pg_dsn()
        with psycopg2.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("SELECT coalesce(max(id), 0) FROM crm.outbox")
            (last_id,) = cur.fetchone()

        cmd = stream_command(float(params["rate"]), int(params["duration_seconds"]), params.get("seed"))
        proc = subprocess.run(cmd, check=False, env={**os.environ, "CRM_PG_DSN": dsn}, capture_output=True, text=True)
        print(proc.stdout, proc.stderr)
        proc.check_returncode()

        with psycopg2.connect(dsn) as conn, conn.cursor() as cur:
            cur.execute("SELECT topic, count(*) FROM crm.outbox WHERE id > %s GROUP BY 1 ORDER BY 1", (last_id,))
            topics = dict(cur.fetchall())
        return {
            "changes": parse_count(proc.stdout, "stream encerrado:"),
            "events": sum(topics.values()),
            "topics": topics,
            "rate": params["rate"],
            "duration_seconds": params["duration_seconds"],
        }

    @task(execution_timeout=timedelta(minutes=10))
    def relay_outbox(stats: dict) -> int:
        import os
        import subprocess

        from common.synth import crm_pg_dsn, parse_count, relay_command

        proc = subprocess.run(relay_command(), check=False, env={**os.environ, "CRM_PG_DSN": crm_pg_dsn()},
                              capture_output=True, text=True)
        print(proc.stdout, proc.stderr)
        proc.check_returncode()
        return parse_count(proc.stdout, "relay:")

    @task
    def publish_generated(stats: dict, published: int) -> dict:
        from common.dispatch import publish

        if not stats["events"]:
            return {"status": "skipped", "reason": "nenhum evento gerado"}
        payload = {"source": "crm_synth", "events": stats["events"], "published": published,
                   "topics": stats["topics"], "rate": stats["rate"], "duration_seconds": stats["duration_seconds"]}
        return publish("crm.synth.generated", payload, get_current_context())

    stats = generate()
    publish_generated(stats, relay_outbox(stats))  # type: ignore


synth_crm_generate()
