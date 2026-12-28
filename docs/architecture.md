# Arquitetura

![arquitetura](../assets/logo.svg)

```mermaid
flowchart LR
  subgraph OLTP["Workload operacional"]
    GEN[crm-synth<br/>gerador sintético] -->|estado + outbox<br/>mesma transação| PG[(Postgres 17<br/>schema crm)]
    PG -->|outbox relay| RP[[Redpanda<br/>crm.&lt;domínio&gt;.&lt;entidade&gt;.v1]]
  end

  subgraph LAKE["Lakehouse — Iceberg no RustFS, catálogo REST Lakekeeper"]
    direction LR
    L[(landing<br/>append-only, cru)]
    SA[(source_aligned<br/>tipado, deduplicado)]
    CA[(consumer_aligned<br/>data products)]
    L --> SA --> CA
  end

  PG -->|CDC pgoutput<br/>Airbyte| L
  RP -->|Airflow: landing_crm_events<br/>pyiceberg| L
  SA -. dbt-trino .-> CA
  TR[Trino] --- LAKE
  AF[Airflow 3] -. orquestra .-> L & SA & CA
  OM[OpenMetadata] -. catálogo, lineage,<br/>qualidade .-> PG & RP & LAKE & AF
```

## Componentes

| Camada | Componente | Papel |
|---|---|---|
| Workload OLTP | **Postgres 17** | banco do CRM (`crm`), e metadados de Airflow, Lakekeeper e OpenMetadata (bancos separados) |
| Dados sintéticos | **crm-synth** (Python) | simula o CRM: 13 entidades / 7 domínios, eventos CloudEvents, transactional outbox |
| Eventos | **Redpanda** (+ Console) | barramento Kafka-compatível, schema registry embutido |
| CDC | **Airbyte** (abctl) | Postgres (pgoutput) → destino *S3 Data Lake* (Iceberg via REST catalog) |
| Storage | **RustFS** | object storage S3-compatível (bucket `lakehouse`) |
| Formato/Catálogo | **Iceberg + Lakekeeper** | tabelas Parquet/ZSTD, catálogo REST com metadados no Postgres |
| Compute | **Trino** | engine SQL do lakehouse e do dbt; catálogo federado `crm_oltp` |
| Transformação | **dbt-trino** | source-aligned e consumer-aligned |
| Orquestração | **Airflow 3** + **dag-dispatcher** (λ) | DAGs encadeadas por eventos com payload (coreografia em `routes.yaml`) |
| Observabilidade | **Prometheus** + **Grafana** (+ OTel Collector, exporters, cAdvisor) | métricas e um dashboard por serviço; eventos/payloads do dispatcher — ver [observability](../observability/README.md) |
| Catálogo | **OpenMetadata** | descoberta, lineage ponta a ponta, testes, glossário/domínios |

## Camadas do lakehouse

As três camadas são *namespaces* Iceberg no mesmo warehouse, nomeadas segundo Data Mesh.

### 1. `landing` — como chegou
- **Append-only e imutável**; nada é atualizado ou deletado (exceto expiração/retention).
- Schema-on-read: eventos guardam o envelope cru em `payload`; o CDC guarda as colunas da origem + metadados `_ab_cdc_*` / `_airbyte_*`.
- Particionada por dia de ingestão.
- Nomes: `<sistema>_<canal>__<domínio>_<entidade>_<versão>` → `crm_events__sales_opportunity_v1`; CDC: `crm_cdc__<tabela>`.

### 2. `source_aligned` — o sistema de origem, confiável
- Um *data product* por fonte, **fiel à semântica da origem** (sem regras de negócio cross-domínio).
- Tipagem, deduplicação (at-least-once → exactly-once lógico), estado corrente via LSN, soft delete (`_is_deleted`).
- Duas famílias, porque são fontes diferentes com perguntas diferentes:
  - `crm_db__<tabela>`: **estado** corrente do OLTP (CDC).
  - `crm_events__<entidade>_events`: **fatos/histórico** de negócio (eventos de domínio).
- Teste de reconciliação entre as duas (`tests/assert_cdc_and_events_agree_on_opportunity_stage.sql`).

### 3. `consumer_aligned` — o que o consumidor precisa
- Data products orientados a uso, organizados por domínio consumidor: `<domínio>__<produto>`.
- Podem cruzar domínios e fontes (ex.: `customer__account_360` usa vendas, pedidos, atendimento e atividades).
- Contrato: descrição, dono (`meta.owner`), testes e `meta.data_product` → publicados no OpenMetadata.

## Fluxos

As DAGs são encadeadas por **coreografia de eventos**: cada DAG termina publicando um evento de pipeline no
λ `dag-dispatcher` (função no formato AWS Lambda), que consulta `routes.yaml` e dispara as DAGs de destino pela API
REST do Airflow com o payload em `dag_run.conf`. Detalhes: [services/dag-dispatcher](../services/dag-dispatcher/README.md).

| DAG | gatilho | publica | payload principal |
|---|---|---|---|
| `synth_crm_generate` | cron 5 min (rajada de 240 s, `rate`/`duration_seconds` via params) | `crm.synth.generated` | eventos gerados por tópico, publicados no Redpanda |
| `landing_crm_events` | λ (`crm.synth.generated`) ou cron 10 min | `crm.landing.events_loaded` | tabelas/linhas gravadas na landing |
| `landing_crm_cdc` | cron 30 min | `crm.landing.cdc_synced` | job do Airbyte |
| `lakehouse_crm_transform` | λ (eventos acima): incremental · cron :45 de hora em hora ou manual: full | `crm.lakehouse.transformed` | modo, seletor dbt, modelos construídos, testes |
| `catalog_openmetadata_ingestion` | λ (escopo lakehouse) ou cron 03:00 (completo) | `crm.catalog.updated` | escopo e modelos (fim da cadeia) |

1. **Eventos**: a DAG `synth_crm_generate` roda `crm-synth stream --sink postgres` em rajadas (estado + `crm.outbox`) e `relay --once` publica no Redpanda (o container `crm-synth-relay` também publica continuamente) → `landing_crm_events` grava na landing. O gerador contínuo `crm-synth-stream` ficou opcional (perfil `synth-stream`); não rode junto com a DAG.
2. **CDC**: `landing_crm_cdc` dispara a conexão Airbyte `crm_cdc_to_landing`.
3. **Transformação**: execuções incrementais reagem a cada landing pelo payload (`crm_events` → `tag:events+`, `crm_cdc` → `tag:cdc+`); de hora em hora (:45) uma execução full (`source_aligned+`) reconstrói tudo e roda os testes que cruzam as duas origens (reconciliação CDC × eventos). Não há barreira entre as landings: cada uma dispara a transform de forma independente.
4. **Catálogo**: quando disparado pela cadeia, reingere só Trino, dbt e contratos; a execução diária faz o escopo completo.

## Notas de operação

- O Lakekeeper devolve aos clientes `py-io-impl=FsspecFileIO` e o endpoint S3 do warehouse; por isso a imagem do Airflow instala `pyiceberg[s3fs]` e o endpoint do warehouse é `host.docker.internal:9000`. Remote signing está desligado.
- O bootstrap do Lakekeeper é idempotente (verifica o warehouse antes de criar): `make up` pode ser repetido.
- `lakehouse_crm_transform` constrói só o que depende de eventos enquanto `AIRBYTE_CRM_CONNECTION_ID` estiver vazio.

## Portas locais

| Serviço | URL |
|---|---|
| Postgres | `localhost:5432` |
| RustFS API / Console | http://localhost:9000 / http://localhost:9001 |
| Lakekeeper | http://localhost:8181 (UI em `/ui`) |
| Trino | http://localhost:8088 |
| Redpanda Kafka / Schema Registry / Console | `localhost:19092` / http://localhost:18081 / http://localhost:8085 |
| Airflow | http://localhost:8080 |
| Airbyte (abctl) | http://localhost:8000 |
| OpenMetadata | http://localhost:8585 |
| Grafana / Prometheus | http://localhost:3000 / http://localhost:9090 |
