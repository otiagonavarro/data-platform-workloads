# ADR 0002 — CDC (Airbyte) e eventos de domínio (outbox) como fontes complementares

**Status:** aceito · **Data:** 2026-12-28

## Contexto
O CRM é um sistema orientado a eventos com um OLTP em Postgres. Precisamos tanto do
**estado** confiável quanto do **histórico de fatos de negócio** (ex.: transições de estágio).

## Decisão
- O gerador grava estado e evento na **mesma transação** (transactional outbox, `crm.outbox`); um relay publica no Redpanda. Evita *dual write*.
- **Airbyte** faz CDC do Postgres via replicação lógica (`pgoutput`, publicação `airbyte_crm_pub`, slot `airbyte_crm_slot`) para a landing, usando o destino *S3 Data Lake* com catálogo REST (Lakekeeper). O outbox fica fora da publicação.
- Eventos chegam na landing por uma DAG Airflow com `pyiceberg` (micro-batch, at-least-once).

## Consequências
- Duas visões source-aligned (`crm_db__*` estado, `crm_events__*` fatos) e um teste de reconciliação entre elas.
- Slot de replicação retém WAL se o Airbyte parar: `max_slot_wal_keep_size=2GB` limita o risco local; o slot só é criado em `make airbyte-setup`.
- Airbyte roda fora do compose (abctl/kind) e acessa os serviços via `host.docker.internal`.
- Alternativa futura: Debezium + Redpanda Connect para CDC em streaming.
