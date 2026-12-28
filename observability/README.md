# Observabilidade

Prometheus coleta métricas de todos os serviços. O Grafana mostra um dashboard por serviço, todos provisionados como código.

```
observability/
├── prometheus/prometheus.yml          # alvos de scrape (make prometheus-reload aplica mudanças)
├── otel-collector/config.yaml         # OTLP (RustFS, Airflow) -> formato Prometheus em :8889
├── blackbox/blackbox.yml              # health checks HTTP/TCP
└── grafana/
    ├── provisioning/datasources/      # Prometheus, platform_ops, airflow, crm (YAML)
    ├── provisioning/dashboards/       # provider: pasta "Data Platform"
    └── dashboards/*.json              # um dashboard por serviço
```

## De onde vêm as métricas

| Serviço | Origem | Dashboard |
|---|---|---|
| todos | blackbox-exporter (health check) + cAdvisor (CPU, memória, rede por container) | **Plataforma — visão geral** (inicial) |
| Postgres | postgres-exporter (role `postgres_exporter`, só `pg_monitor`) | Postgres — OLTP e metadados |
| Redpanda | nativo `:9644/public_metrics` | Redpanda — streaming |
| RustFS | OTLP (`RUSTFS_OBS_ENDPOINT`) -> otel-collector | RustFS — object storage |
| Lakekeeper | nativo `:9000/metrics` | Lakekeeper — catálogo Iceberg REST |
| Trino | nativo `/metrics` (header `X-Trino-User`) | Trino — engine SQL |
| Airflow | OTLP (`AIRFLOW__METRICS__OTEL_ON`) -> otel-collector + banco de metadados | Airflow — orquestração |
| dag-dispatcher | `platform_ops.dispatch.events` | DAG Dispatcher — eventos de pipeline |
| OpenMetadata / Elasticsearch | nativo `:8586/prometheus` + elasticsearch-exporter | OpenMetadata — catálogo e busca |
| Airbyte (abctl) | health check da API, slot de replicação no Postgres, DAG `landing_crm_cdc`, cAdvisor do node kind | Airbyte — CDC |
| crm-synth | `crm.outbox` (somente leitura) + Redpanda | Gerador sintético e outbox |

Todos os dashboards têm a tag `data-platform` e um menu "Dashboards da plataforma" no topo que leva aos outros.
Os dashboards provisionados não podem ser editados pela UI. Para mudar um, edite o JSON (ou exporte da UI
uma cópia editada) e o Grafana recarrega o arquivo sozinho.

## Notas

- O Airbyte roda fora do compose, no kind do abctl. O alvo `host.docker.internal:18080` em `prometheus.yml` precisa
  bater com a porta publicada (`docker port airbyte-abctl-control-plane`).
- O lag do consumer group `lakehouse-landing` sobe e volta a zero a cada execução da DAG `landing_crm_events`
  (consumo em lote a cada 10 min). Isso é esperado.
- O Elasticsearch fica `yellow` em nó único (réplicas não alocadas). Isso é esperado.
- Retenção do Prometheus: `PROMETHEUS_RETENTION` (padrão 15d).
