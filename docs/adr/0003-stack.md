# ADR 0003 — Escolhas de stack

**Status:** aceito · **Data:** 2026-12-28

| Decisão | Escolha | Alternativas consideradas | Motivo |
|---|---|---|---|
| Engine SQL / dbt | Trino | Spark, DuckDB | dbt-trino maduro, Iceberg completo (merge, time travel), conector nativo no OpenMetadata, leve para local |
| Catálogo Iceberg | Lakekeeper (REST) | Nessie, Polaris | Rust, leve, metadados no Postgres existente, REST padrão (Trino, pyiceberg, Airbyte) |
| Broker | Redpanda | Kafka KRaft | binário único, Kafka API, schema registry embutido |
| Object storage | RustFS | MinIO | S3-compatível, leve, licença Apache-2.0 |
| Contratos de eventos | JSON Schema (serializado em YAML) gerado dos modelos Pydantic | Avro/Protobuf | um único ponto de verdade; CI falha se `contracts/` divergir |
