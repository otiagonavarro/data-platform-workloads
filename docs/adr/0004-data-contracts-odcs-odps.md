# ADR 0004 — Data contracts em ODCS e data products em ODPS (Bitol)

**Status:** aceito · **Data:** 2026-12-28

## Contexto
O catálogo (OpenMetadata) precisa expor, além de metadados técnicos, **contratos** (schema, qualidade, SLA, dono) e
**data products** (portas de entrada/saída por domínio), versionados no repo e portáveis entre ferramentas.

## Decisão
- **ODCS v3.1.0** para data contracts, um por tabela source-aligned e consumer-aligned, **gerados do dbt**
  (fonte única: modelos, `meta` e testes). O OM importa ODCS nativamente.
- **ODPS v1.1.0 da Bitol** para data products: mesma família do ODCS (output ports referenciam `contractId`).
  O OM 2.1.2 importa apenas o ODPS da Linux Foundation, então o script `contracts.py apply` traduz para a API de
  Data Products (domínio, assets, input/output ports).
- Arquivos em YAML; validação contra os JSON Schemas oficiais (cópia em `catalog/openmetadata/schemas/`) no CI.

## Consequências
- Mudar um modelo dbt exige `make catalog-contracts-generate` e revisão do diff do contrato.
- Regras de qualidade continuam executadas pelo dbt (`createTestCases=false` no import) para evitar duplicidade.
- Breaking changes de contrato devem subir `version` (major) e, se for o caso, criar uma nova output port.
