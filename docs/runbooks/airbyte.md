# Runbook — Airbyte (CDC Postgres → landing)

1. Suba o core: `make up-core` (Postgres com `wal_level=logical` e publicação `airbyte_crm_pub` já criada no init).
2. Instale o Airbyte: `make airbyte-install` (usa `abctl`; anote client id/secret de `abctl local credentials`).
3. Preencha `AIRBYTE_CLIENT_ID` / `AIRBYTE_CLIENT_SECRET` no `.env`.
4. `make airbyte-setup` → cria o slot `airbyte_crm_slot`, a source `crm_postgres_cdc`, a destination
   `lakehouse_landing_iceberg` e a conexão `crm_cdc_to_landing` (namespace `landing`, prefixo `crm_cdc__`, `incremental_append`).
5. Copie o `AIRBYTE_CRM_CONNECTION_ID` impresso para o `.env` e `make up` (recria o Airflow).
6. Ative a DAG `landing_crm_cdc`.

## Troubleshooting da instalação
- **`unable to install helm: context deadline exceeded`**: o Helm espera todos os pods ficarem prontos. Veja qual travou:
  `kubectl --kubeconfig ~/.airbyte/abctl/abctl.kubeconfig -n airbyte-abctl get pods`.
  `ImagePullBackOff` com tag `not found` (ex.: `airbyte/connector-builder-server:2.0.1`) indica um **abctl antigo**
  apontando para um chart cujas imagens não existem mais. Atualize (`brew upgrade abctl`, use >= 0.30) e rode
  `abctl local install` de novo (os dados da instalação anterior são mantidos).
- **UI retorna 503** após upgrade parcial com abctl antigo: o chart 2.x não tem mais `webapp` (a UI é servida pelo `server`),
  mas o ingress criado pelo abctl antigo ainda aponta para `airbyte-abctl-airbyte-webapp-svc`. Paliativo:
  `kubectl --kubeconfig ~/.airbyte/abctl/abctl.kubeconfig -n airbyte-abctl patch ingress ingress-abctl --type=json -p='[{"op":"replace","path":"/spec/rules/0/http/paths/0/backend/service","value":{"name":"airbyte-abctl-airbyte-server-svc","port":{"number":8001}}}]'`.
  Solução definitiva: atualizar o abctl e reinstalar.
- **`spec.selector: ... field is immutable`** ao atualizar de 1.x para 2.x: o chart novo muda o selector dos Deployments.
  Apague apenas os Deployments (dados ficam nos StatefulSets `airbyte-db`/`airbyte-minio`) e reinstale:
  `KUBECONFIG=~/.airbyte/abctl/abctl.kubeconfig kubectl -n airbyte-abctl delete deploy -l app.kubernetes.io/instance=airbyte-abctl`
  e `abctl local install --port <porta>`.
- O cluster kind usa ~6–8 GB; com OpenMetadata + Trino no ar, aumente a memória da VM do Docker ou derrube o perfil `catalog` durante a instalação.

## Configuração como código
`ingestion/airbyte/resources/` é a fonte da verdade e `make airbyte-setup` é idempotente: cria o que falta e **sobrescreve**
com PATCH o que já existe. Mudanças feitas pela UI do Airbyte são perdidas na próxima execução; altere os YAML.
Estrutura e convenções: [ingestion/airbyte/README.md](../../ingestion/airbyte/README.md).

Ao adicionar uma tabela ao CRM, inclua o stream em `resources/connections/crm_cdc_to_landing.yaml` e a tabela na publicação
(`infra/postgres/init/sql/airbyte_cdc.sql`).

## Rede
O Airbyte roda em kind (fora do compose) e acessa Postgres, RustFS e Lakekeeper por `host.docker.internal`.
O Lakekeeper devolve aos clientes o endpoint S3 do *storage profile* do warehouse, e ele sobrepõe o configurado no
cliente. Por isso o profile usa `LAKEKEEPER_STORAGE_ENDPOINT=http://host.docker.internal:9000`, que resolve no compose e
no kind, e o remote signing fica desligado (os clientes usam as próprias credenciais). O `lakekeeper-bootstrap`
reaplica o profile a cada `make up`.

## Pontos para validar na sua versão do Airbyte
- Os YAML em `ingestion/airbyte/resources/` seguem o spec dos conectores `source-postgres` e `destination-s3-data-lake`.
  Se a API recusar algum campo, compare com `GET /api/public/v1/sources/{id}` ou com o formulário da UI.
- O destino envia `warehouse_location` como o parâmetro *warehouse* do catálogo REST; com o Lakekeeper ele
  precisa ser o **nome** do warehouse (`lakehouse`), não um caminho `s3://` (erro `NoSuchWarehouseException`).

## Colunas de metadados do Airbyte na landing
`_airbyte_extracted_at` é bigint (epoch ms), `_ab_cdc_lsn` é double e `_ab_cdc_updated_at`/`_ab_cdc_deleted_at` são varchar ISO
(`''` quando ausente). A macro `cdc_current_state` faz as conversões.

## Operação
- Lag/retention do slot: `SELECT slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) FROM pg_replication_slots;`
- Remover o CDC: apague a conexão no Airbyte e `SELECT pg_drop_replication_slot('airbyte_crm_slot');`
