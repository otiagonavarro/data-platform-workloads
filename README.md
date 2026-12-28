<p align="center"><img src="assets/logo.svg" width="160" alt="logo"></p>

# data-platform-workloads

Monorepo de uma plataforma de dados local e completa em torno de um **CRM sintético**:
OLTP em Postgres, eventos de domínio no Redpanda, CDC com Airbyte, lakehouse **Iceberg/Parquet no RustFS**
(catálogo REST **Lakekeeper**), **Trino + dbt**, orquestração com **Airflow 3** e catálogo no **OpenMetadata**.

```
landing  ──►  source_aligned  ──►  consumer_aligned
(cru, append)  (por fonte, tipado)   (data products por domínio consumidor)
```

Detalhes em [docs/architecture.md](docs/architecture.md) e nas [ADRs](docs/adr).

## Estrutura

Organizada pelo ciclo de vida do dado: **produzir → ingerir → transformar → orquestrar → catalogar**.

```
.
├── docker-compose.yml                 # stack local com perfis (core, streaming, orchestration, catalog)
├── Makefile                           # make help
├── .env.schema                        # variáveis, versões e validação (varlock); segredos locais em .env
│
├── infra/                             # runtime da plataforma (bootstrap dos serviços do compose)
│   ├── postgres/init/                 #   bancos/roles, schema OLTP do CRM (sql/), publicação CDC
│   ├── rustfs/                        #   criação do bucket
│   ├── lakekeeper/                    #   warehouse Iceberg (storage profile)
│   └── trino/catalog/                 #   catálogos lakehouse (Iceberg REST) e crm_oltp (Postgres)
│
├── services/                          # PRODUZIR: workloads operacionais
│   ├── synthetic-data-generator/      #   crm-synth: OLTP + outbox + eventos CloudEvents
│   └── dag-dispatcher/                #   handler estilo AWS Lambda: coreografia das DAGs por eventos (routes.yaml)
├── contracts/                         # contratos de dados versionados
│   ├── events/<domínio>/              #   JSON Schema (YAML) por tópico, gerados e verificados no CI
│   └── orchestration/                 #   evento de pipeline enviado ao λ dag-dispatcher
│
├── ingestion/                         # INGERIR: fontes -> landing
│   └── airbyte/                       #   CDC do Postgres (Airbyte via abctl)
│       ├── resources/{sources,destinations,connections}/
│       ├── scripts/apply.py           #   aplica resources/ (idempotente)
│       └── sql/                       #   slot de replicação
│
├── transformation/                    # TRANSFORMAR: landing -> source_aligned -> consumer_aligned
│   └── dbt/
│       ├── macros/                    #   cdc_current_state, typed_event_log, ...
│       ├── models/landing/            #   sources (CDC e eventos)
│       ├── models/source_aligned/     #   crm_db (CDC) e crm_events (eventos)
│       ├── models/consumer_aligned/   #   data products por domínio
│       └── tests/                     #   testes singulares (reconciliação)
│
├── orchestration/                     # ORQUESTRAR
│   └── airflow/
│       ├── dags/synthetic/            #   synth_crm_generate (rajadas do crm-synth no OLTP)
│       ├── dags/landing/              #   landing_crm_events (Redpanda), landing_crm_cdc (Airbyte)
│       ├── dags/transform/            #   lakehouse_crm_transform (dbt)
│       ├── dags/catalog/              #   catalog_openmetadata_ingestion
│       ├── dags/common/               #   assets e código compartilhado (ex.: ingestor Kafka -> Iceberg)
│       └── tests/
│
├── catalog/                           # CATALOGAR
│   └── openmetadata/
│       ├── ingestion/                 #   workflows por tipo de serviço: database/, messaging/, pipeline/
│       ├── domains/                   #   domínios Data Mesh
│       ├── data-contracts/odcs/       #   ODCS v3.1.0 por tabela (gerados do dbt)
│       ├── data-products/odps/        #   ODPS v1.1.0 (Bitol) por data product
│       └── scripts/contracts.py       #   generate | validate | apply
│
├── observability/                     # OBSERVAR
│   ├── prometheus/                    #   alvos de scrape de todos os serviços
│   ├── otel-collector/                #   OTLP (RustFS, Airflow) -> Prometheus
│   ├── blackbox/                      #   health checks
│   └── grafana/                       #   datasources (YAML) e um dashboard por serviço, como código
│
└── docs/                              # arquitetura, modelo de domínio, ADRs, runbooks
```

## Domínios do CRM

| Domínio | Entidades |
|---|---|
| organization | teams, users |
| customer | accounts, contacts |
| product | products |
| marketing | campaigns, campaign_members |
| sales | leads, opportunities, opportunity_line_items, orders |
| engagement | activities |
| service | cases |

Modelo completo em [docs/crm-domain-model.md](docs/crm-domain-model.md).

## Início rápido

Requisitos: Docker (≈12 GB de RAM com o perfil `catalog`), `uv`, `varlock` (ou `npx`), `abctl` (para o Airbyte).

```bash
make env                 # valida .env.schema + .env com o varlock
make up                  # core + streaming + orchestration
make seed                # 180 dias de histórico no OLTP (scale=small)
# Airflow: http://localhost:8080 → ative synth_crm_generate, landing_crm_events e lakehouse_crm_transform

make airbyte-install && make airbyte-setup   # CDC (ver docs/runbooks/airbyte.md)
make up-catalog          # + OpenMetadata (ver catalog/openmetadata/README.md)

make trino               # SELECT * FROM consumer_aligned.customer__account_360 LIMIT 10;
```

## Serviços, URLs e credenciais (local)

Os valores abaixo são os padrões locais (`.env.schema` / `.env`), apenas para desenvolvimento. Se você alterou o `.env`, valem os seus.

| Serviço | URL / endereço | Usuário | Senha | Observação |
|---|---|---|---|---|
| Airflow | http://localhost:8080 | — | — | sem login (SimpleAuthManager, todos admin) |
| Grafana | http://localhost:3000 | `admin` | `admin` | dashboards de todos os serviços (pasta *Data Platform*); troque a senha |
| Prometheus | http://localhost:9090 | — | — | métricas de todos os serviços; alvos em `/targets` |
| dag-dispatcher (λ) | http://localhost:9100/2015-03-31/functions/function/invocations | — | — | invocação local no formato AWS Lambda |
| OpenMetadata | http://localhost:8585 | `admin@open-metadata.org` | `admin` | troque após o 1º acesso; admin/health em `:8586` |
| Airbyte | http://localhost:18080 | `abctl local credentials` | `abctl local credentials` | client id/secret também saem desse comando; porta definida por `AIRBYTE_PORT` (confira com `docker port airbyte-abctl-control-plane`) |
| Trino (UI e JDBC) | http://localhost:8088 | qualquer (ex.: `admin`) | — | catálogos `lakehouse` (Iceberg) e `crm_oltp` (Postgres) |
| Lakekeeper (Iceberg REST) | http://localhost:8181/catalog · UI em http://localhost:8181/ui | — | — | sem autenticação; warehouse `lakehouse` |
| RustFS Console | http://localhost:9001 | `rustfsadmin` | `rustfsadmin` | bucket `lakehouse` |
| RustFS API S3 | http://localhost:9000 | `rustfsadmin` (access key) | `rustfsadmin` (secret key) | região `us-east-1`, path-style |
| Redpanda Console | http://localhost:8085 | — | — | tópicos `crm.*`, consumer groups, schemas |
| Redpanda Kafka | `localhost:19092` | — | — | interno: `redpanda:9092` |
| Schema Registry | http://localhost:18081 | — | — | interno: `http://redpanda:8081` |
| Postgres (superuser) | `localhost:5432` | `postgres` | `postgres` | |
| Postgres — CRM (OLTP) | `localhost:5432/crm` | `crm_app` | `crm_app` | schema `crm` |
| Postgres — CDC Airbyte | `localhost:5432/crm` | `airbyte` | `airbyte` | role com REPLICATION, só leitura |
| Postgres — Airflow | `localhost:5432/airflow` | `airflow` | `airflow` | metadados do Airflow |
| Postgres — Lakekeeper | `localhost:5432/lakekeeper` | `lakekeeper` | `lakekeeper` | metadados do catálogo Iceberg |
| Postgres — platform_ops | `localhost:5432/platform_ops` | `dag_dispatcher` / `grafana_reader` | `dag_dispatcher` / `grafana` | auditoria do dispatcher (`dispatch.events`) |
| Postgres — monitoramento | `localhost:5432/postgres` | `postgres_exporter` | `postgres_exporter` | role `pg_monitor` do postgres-exporter |
| Postgres — OpenMetadata | `localhost:5432/openmetadata_db` | `openmetadata` | `openmetadata` | |

Exemplos:

```bash
psql postgresql://crm_app:crm_app@localhost:5432/crm -c "select count(*) from crm.opportunities"
make trino   # SELECT * FROM lakehouse.consumer_aligned.sales__opportunity_stage_history LIMIT 10;
```

## Desenvolvimento

```bash
make test        # pytest do gerador e das DAGs
make lint
make dbt-parse   # valida o projeto dbt sem conectar
make contracts   # regenera contracts/events após mudar modelos
```

O modelo das entidades é a **fonte única** de `models.py`, do DDL Postgres e dos modelos source-aligned do dbt.
Ao mudar uma entidade, atualize os três (e rode `make contracts`).
