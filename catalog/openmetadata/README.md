# OpenMetadata

```
catalog/openmetadata/
├── ingestion/                       # workflows `metadata ingest` por tipo de serviço do OM
│   ├── database/                    #   postgres_crm, trino_lakehouse, dbt_lakehouse
│   ├── messaging/                   #   redpanda_crm
│   └── pipeline/                    #   airflow, airbyte
├── domains/domains.yaml             # domínios Data Mesh (Source-aligned / Consumer-aligned)
├── data-contracts/odcs/             # ODCS v3.1.0 — um contrato por tabela (GERADOS a partir do dbt)
│   ├── source_aligned/{crm_db,crm_events}/
│   └── consumer_aligned/<domínio>/
├── data-products/odps/              # ODPS v1.1.0 (Bitol) — mantidos à mão
│   ├── source_aligned/              #   crm_operational_state, crm_domain_events
│   └── consumer_aligned/<domínio>/  #   sales_pipeline, funnel_velocity, sales_performance, account_360, case_sla, campaign_performance
├── schemas/                         # JSON Schemas oficiais ODCS/ODPS (cópia local para validação offline)
└── scripts/contracts.py             # generate | validate | apply
```

## Ingestão de metadados

Executada pela DAG `catalog_openmetadata_ingestion` com `metadata ingest -c` (venv isolado na imagem do Airflow).

| arquivo | serviço no OM | o que traz |
|---|---|---|
| `database/postgres_crm.yaml` | `crm_postgres` | schema OLTP `crm` (FKs, comentários) |
| `messaging/redpanda_crm.yaml` | `crm_redpanda` | tópicos `crm.*` + amostras |
| `database/trino_lakehouse.yaml` | `lakehouse_trino` | tabelas Iceberg das 3 camadas |
| `database/dbt_lakehouse.yaml` | `lakehouse_trino` | lineage, descrições, testes e `meta` do dbt |
| `pipeline/airflow.yaml` | `platform_airflow` | DAGs como pipelines |
| `pipeline/airbyte.yaml` | `platform_airbyte` | conexão CDC e lineage Postgres → landing |

## Data contracts (ODCS) e data products (ODPS)

| padrão | versão | onde | origem |
|---|---|---|---|
| [ODCS](https://bitol-io.github.io/open-data-contract-standard/) — Open Data Contract Standard | v3.1.0 | `data-contracts/odcs/` | **gerado** do dbt: tipos (catalog), descrições, `meta` (domínio, PII, owner) e testes → regras de qualidade |
| [ODPS](https://bitol-io.github.io/open-data-product-standard/) — Open Data Product Standard (Bitol) | v1.1.0 | `data-products/odps/` | **mantido à mão**; output/input ports referenciam o `contractId` dos ODCS |

Mapeamento dos testes dbt para qualidade ODCS: `not_null` → `nullValues = 0`, `unique` → `duplicateValues = 0`,
`accepted_values` → `invalidValues = 0` (`validValues`), `relationships` → regra `sql` de integridade; toda tabela
tem `rowCount > 0`. Colunas `meta.pii` viram `classification: restricted` + tag `pii`.

```bash
make dbt-build && (cd transformation/dbt && dbt docs generate)   # artefatos que alimentam o generate
make catalog-contracts-generate    # regenera os ODCS após mudar modelos dbt
make catalog-contracts-validate    # schemas oficiais + referências cruzadas (também roda no CI)
make catalog-contracts-apply       # publica no OpenMetadata (também roda na DAG, após o dbt)
```

O `apply` é idempotente e trata o repo como fonte da verdade:
1. cria/atualiza os **domínios** (`domains.yaml`);
2. importa cada **ODCS** no OM (`PUT /v1/dataContracts/odcs/yaml`, `mode=replace`) ligado à tabela
   `lakehouse_trino.lakehouse.<camada>.<tabela>`. `createTestCases=false`: a execução dos testes continua no dbt,
   cujos resultados chegam ao OM pela ingestão `dbt_lakehouse`;
3. cria/atualiza cada **data product** e liga as tabelas: domínio → asset → output ports; input ports = contratos de que depende.

O OM não importa o ODPS da Bitol (ele importa o ODPS da Linux Foundation), por isso o `apply` traduz o ODPS para a API de
Data Products. O OM atribui ids próprios aos contratos; a exportação ODCS dele não é idêntica ao arquivo do repo.

## Primeira configuração

1. `make up-catalog` e acesse http://localhost:8585 (admin@open-metadata.org / admin — troque).
2. Settings → Bots → `ingestion-bot` → copie o token para `OM_INGESTION_BOT_TOKEN` no `.env`.
3. `make up` (recria o Airflow com o token) e dispare a DAG `catalog_openmetadata_ingestion`.

## Convenções sugeridas no catálogo

- **Classificação `Layer`**: `Landing`, `SourceAligned`, `ConsumerAligned` (o dbt já publica `meta.layer`).
- **Domínios** (OM Domains): organization, customer, product, marketing, sales, engagement, service.
- **Data Products** no consumer-aligned: valores de `meta.data_product` nos modelos.
- Colunas `meta.pii: true` → tag `PII.Sensitive`.
