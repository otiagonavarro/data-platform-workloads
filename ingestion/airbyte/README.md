# Airbyte — ingestão por CDC

Configuração declarativa dos recursos do Airbyte (instalado via `abctl`, fora do compose).

```
ingestion/airbyte/
├── resources/
│   ├── sources/crm_postgres_cdc.yaml                 # Postgres do CRM, CDC pgoutput
│   ├── destinations/lakehouse_landing_iceberg.yaml   # Iceberg no RustFS via Lakekeeper (namespace landing)
│   └── connections/crm_cdc_to_landing.yaml           # 13 streams -> landing.crm_cdc__* (incremental_append)
├── scripts/apply.py                                  # aplica resources/ (idempotente, repo = fonte da verdade)
└── sql/create_replication_slot.sql                   # slot lógico criado antes do apply
```

- `make airbyte-setup` cria o slot de replicação e aplica todos os recursos.
- Cada arquivo tem `name` igual ao nome do arquivo; connections referenciam `source`/`destination` por `name`.
- `${VAR}` é preenchido a partir do `.env`; nenhum segredo fica no repo.
- Mudanças feitas pela UI são sobrescritas na próxima execução — altere os YAML.

Operação, troubleshooting e rede: [docs/runbooks/airbyte.md](../../docs/runbooks/airbyte.md).
