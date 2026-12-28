# dag-dispatcher — serviço de handler (estilo AWS Lambda)

Serviço que recebe **eventos de pipeline** publicados pelas DAGs e dispara as DAGs seguintes pela API REST do
Airflow, repassando o payload em `dag_run.conf`. Empacotado na imagem oficial `public.ecr.aws/lambda/python`
(com o Runtime Interface Emulator): o mesmo artefato roda no compose e como função no AWS Lambda.

```
services/dag-dispatcher/
├── src/dag_dispatcher/
│   ├── handler.py        # handler(event, context) — entrypoint Lambda
│   └── routes.yaml       # coreografia: evento -> DAGs de destino
├── tests/
├── Dockerfile            # FROM public.ecr.aws/lambda/python:3.12, CMD dag_dispatcher.handler.handler
└── pyproject.toml
```

## Fluxo

```mermaid
sequenceDiagram
  participant A as DAG landing_crm_events
  participant L as λ dag-dispatcher
  participant API as Airflow REST API
  participant B as DAG lakehouse_crm_transform
  participant C as DAG catalog_openmetadata_ingestion
  A->>L: crm.landing.events_loaded {payload: tabelas/linhas}
  L->>API: POST /api/v2/dags/lakehouse_crm_transform/dagRuns (conf.payload)
  API-->>B: dag_run (conf)
  B->>B: dbt build --select tag:events+
  B->>L: crm.lakehouse.transformed {payload: modelos construídos}
  L->>API: POST .../catalog_openmetadata_ingestion/dagRuns
  API-->>C: dag_run (scope=lakehouse)
  C->>L: crm.catalog.updated (fim da cadeia)
```

- Rotas em [`src/dag_dispatcher/routes.yaml`](src/dag_dispatcher/routes.yaml); as DAGs só publicam eventos.
- Contrato do evento: [`contracts/orchestration/dag-dispatch-event.v1.schema.yaml`](../../contracts/orchestration/dag-dispatch-event.v1.schema.yaml).
- `correlation_id` nasce na primeira DAG e atravessa a cadeia (`dag_run.conf.trigger.correlation_id`).
- `dag_run_id` determinístico (`dispatch__<evento>__<dag origem>__<run origem>`): retries não duplicam execuções.

## Acompanhamento (dashboard)

Cada invocação é gravada em `platform_ops.dispatch.events` (evento, origem, `correlation_id`, payload, DAGs
disparadas, status, erro, duração) quando `AUDIT_PG_DSN` está definido. Falhas de gravação vão só para o log e
nunca impedem o disparo.

**Grafana → http://localhost:3000 → pasta Data Platform → "DAG Dispatcher — eventos de pipeline"**:
- eventos no período, erros, DAGs disparadas, cadeias e latência p95;
- eventos por minuto por tipo e duração p50/p95;
- tabela com o **payload** de cada evento (JSON expandível), filtrável por evento e `correlation_id`;
- latência ponta a ponta de cada cadeia (landing → transform → catálogo);
- execuções criadas no Airflow (`dispatch__*`) com estado, duração e o `conf` recebido.

Provisionamento como código em [`observability/grafana`](../../observability/grafana); banco/permissões em
`infra/postgres/init/20-platform-ops.sh` (`make platform-ops-migrate` aplica numa instância existente).

Invocar localmente:

```bash
curl -s localhost:9100/2015-03-31/functions/function/invocations -d '{
  "event": "crm.landing.events_loaded",
  "source": {"dag_id": "manual", "run_id": "teste-1"},
  "payload": {"source": "crm_events", "rows": 1}}'
```

Desenvolvimento: `uv sync && uv run pytest` (ou `make test` na raiz).
