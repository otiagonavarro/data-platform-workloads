# crm-synth — gerador de dados sintéticos de CRM

Simula um CRM B2B (13 entidades em 7 domínios: organization, customer, product,
marketing, sales, engagement, service) com ciclo de vida coerente:
lead → qualificação → conversão (conta + contato + oportunidade) → estágios →
ganho (pedido) / perda, campanhas, atividades e chamados com SLA/CSAT.

Cada mudança de estado vira um **evento de domínio** (envelope CloudEvents 1.0,
*event-carried state transfer*: `data` traz o snapshot completo da entidade).

## Sinks

| sink | o que faz |
|---|---|
| `postgres` | grava no OLTP (`crm.*`) **e** no `crm.outbox` na mesma transação (transactional outbox). Fonte do CDC do Airbyte. |
| `kafka`    | publica direto no Redpanda (sem banco). |
| `jsonl`    | grava `out/<tópico>.jsonl` (debug / testes). |

`crm-synth relay` lê o outbox e publica no Redpanda (at-least-once, `event_id` idempotente).

## Uso

```bash
uv sync
uv run crm-synth seed --scale small --days 180 --sink postgres   # histórico de 180 dias
uv run crm-synth stream --rate 5 --sink postgres                 # tempo real (ações/s)
uv run crm-synth relay                                           # outbox -> Redpanda
uv run crm-synth contracts export --out ../../contracts/events   # JSON Schemas (YAML) dos eventos
uv run pytest
```

Na plataforma, a geração contínua é feita pela DAG **`synth_crm_generate`** (Airflow, a cada 5 min, parâmetros
`rate`, `duration_seconds` e `seed`), que roda esta CLI num virtualenv da imagem do Airflow. O container
`crm-synth-stream` (`docker compose --profile synth-stream up -d`) é a alternativa sem Airflow; não use os dois juntos.

Variáveis: `CRM_PG_DSN`, `KAFKA_BOOTSTRAP_SERVERS`, `SYNTH_OUTPUT_DIR`.

Tópicos: `crm.<domínio>.<entidade>.v1` — tipos de evento: `crm.<domínio>.<entidade>.<ação>`
(ex.: `crm.sales.opportunity.stage_changed`, `crm.sales.lead.converted`, `crm.service.case.resolved`).
