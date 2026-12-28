# ADR 0001 — Três camadas: landing, source-aligned, consumer-aligned

**Status:** aceito · **Data:** 2026-12-28

## Contexto
Medallion (bronze/silver/gold) mistura critérios técnicos e de negócio. Queremos que as
camadas comuniquem **propriedade e contrato** (Data Mesh) e que o catálogo (OpenMetadata) reflita isso.

## Decisão
- `landing`: cópia fiel e imutável do que chegou (eventos crus, CDC append).
- `source_aligned`: data products alinhados às fontes (sistema produtor), tipados e deduplicados, sem regras cross-domínio.
- `consumer_aligned`: data products orientados ao consumo, podem combinar domínios e fontes.

"Producer-aligned" foi descartado como nome da 3ª camada por ser sinônimo de source-aligned em Data Mesh.

## Consequências
- Landing também é Iceberg (não arquivos soltos): um único catálogo, time travel, governança e lineage no OM desde a entrada.
- Reprocessamento sempre possível a partir da landing.
- Retenção da landing precisa de política explícita (expire_snapshots / remoção de partições antigas).
