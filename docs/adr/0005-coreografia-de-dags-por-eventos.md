# ADR 0005 — Encadeamento de DAGs por eventos via função (estilo Lambda)

**Status:** aceito · **Data:** 2026-12-28

## Contexto
O encadeamento por Assets do Airflow não carrega payload de negócio entre DAGs e acopla cada DAG à seguinte.
Queremos que cada DAG informe *o que aconteceu* (ex.: quais tabelas mudaram) e que a próxima use isso.

## Decisão
- Cada DAG termina com uma task que publica um **evento de pipeline** (`<domínio>.<área>.<ação>`) com payload.
- Um serviço no estilo **AWS Lambda** (`services/dag-dispatcher`, imagem `public.ecr.aws/lambda/python`)
  roteia o evento (`routes.yaml`) e dispara as DAGs de destino via API REST do Airflow (`conf.trigger` + `conf.payload`).
- `dag_run_id` determinístico a partir da execução de origem (idempotência em retries); `correlation_id` atravessa a cadeia.
- Contrato do evento versionado em `contracts/orchestration/dag-dispatch-event.v1.schema.yaml`.

- A transform não espera as duas landings (sem barreira/estado no dispatcher): execuções **incrementais** por evento
  (`tag:events+` / `tag:cdc+`) + execução **full** de hora em hora (`source_aligned+`) que cobre o que cruza as origens.

## Consequências
- DAGs desacopladas: mudar a coreografia é editar `routes.yaml`, não as DAGs.
- O payload dirige a execução (ex.: seletor dbt por origem), substituindo a variável que ligava/desligava o CDC.
- O dispatcher vira dependência das DAGs: se estiver fora do ar, a task `publish_*` falha (e é reexecutada pelos retries).
- Em produção, o mesmo código roda como AWS Lambda; trocar a autenticação local (`GET /auth/token`, modo all_admins)
  por credenciais (`AIRFLOW_API_USERNAME/PASSWORD`) ou pelo provedor de auth do ambiente.
