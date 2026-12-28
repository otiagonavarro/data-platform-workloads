SHELL := /bin/bash
.DEFAULT_GOAL := help

# Variáveis de ambiente via varlock: .env.schema (validação + valores não sensíveis) + .env (segredos locais).
# Usa o varlock instalado ou, se não houver, `npx -y varlock`.
VARLOCK := $(shell command -v varlock >/dev/null 2>&1 && echo varlock || echo npx -y varlock)
RUN := $(VARLOCK) run --
COMPOSE := $(RUN) docker compose
ALL_PROFILES := streaming,orchestration,catalog

SYNTH := services/synthetic-data-generator
DBT_DIR := transformation/dbt

help: ## lista os comandos
	@grep -hE '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

env: ## valida o ambiente (.env.schema + .env) com o varlock
	@$(VARLOCK) load > /dev/null && echo "ambiente válido"

# ------------------------------------------------------------------ stack
up: env ## sobe core + perfis de COMPOSE_PROFILES
	$(COMPOSE) up -d --build

up-core: env ## sobe só o core (postgres, rustfs, lakekeeper, trino)
	$(RUN) env COMPOSE_PROFILES= docker compose up -d

up-catalog: env ## sobe tudo, incluindo OpenMetadata
	$(RUN) env COMPOSE_PROFILES=$(ALL_PROFILES) docker compose up -d --build

down: ## para os containers (mantém volumes)
	$(RUN) env COMPOSE_PROFILES=$(ALL_PROFILES) docker compose down

nuke: ## para e APAGA todos os volumes
	$(RUN) env COMPOSE_PROFILES=$(ALL_PROFILES) docker compose down -v

ps: ## status dos serviços
	$(COMPOSE) ps

logs: ## segue logs (s=<serviço>)
	$(COMPOSE) logs -f $(s)

# -------------------------------------------------------------- generator
seed: ## backfill de histórico no OLTP (scale=small days=180)
	$(COMPOSE) run --rm --no-deps crm-synth-stream seed --sink postgres --scale $(or $(scale),small) --days $(or $(days),180)

relay-once: ## publica todo o outbox pendente no Redpanda e sai
	$(COMPOSE) run --rm crm-synth-relay relay --once

contracts: ## regenera os contratos (JSON Schema em YAML) dos eventos em contracts/events
	cd $(SYNTH) && uv run crm-synth contracts export --out ../../contracts/events

# ---------------------------------------------------------- observabilidade
platform-ops-migrate: ## aplica platform_ops (auditoria do dispatcher), roles de observabilidade e permissões do Grafana (idempotente)
	$(COMPOSE) exec -T postgres bash /docker-entrypoint-initdb.d/20-platform-ops.sh
	$(COMPOSE) exec -T postgres bash /docker-entrypoint-initdb.d/30-observability.sh

prometheus-reload: ## recarrega observability/prometheus/prometheus.yml sem reiniciar
	curl -sf -X POST http://localhost:9090/-/reload && echo "prometheus recarregado"

# ---------------------------------------------------------------- airbyte
airbyte-install: ## instala Airbyte local via abctl (kind); requer abctl >= 0.30
	abctl version
	$(RUN) sh -c 'abctl local install --low-resource-mode --port "$$AIRBYTE_PORT"'
	abctl local credentials

airbyte-setup: ## cria slot de replicação + source/destination/connection no Airbyte
	$(RUN) sh -c 'docker compose exec -T postgres psql -U "$POSTGRES_SUPERUSER" -d crm -f -' < ingestion/airbyte/sql/create_replication_slot.sql
	$(RUN) uv run --no-project -q --with pyyaml python ingestion/airbyte/scripts/apply.py

# ---------------------------------------------------------- catálogo (OM)
CONTRACTS := uv run --no-project -q --with pyyaml --with jsonschema python catalog/openmetadata/scripts/contracts.py

catalog-contracts-generate: ## regenera os ODCS a partir do dbt (requer dbt docs generate)
	$(CONTRACTS) generate

catalog-contracts-validate: ## valida ODCS/ODPS contra os schemas oficiais e referências cruzadas
	$(CONTRACTS) validate

catalog-contracts-apply: ## publica domínios, data contracts e data products no OpenMetadata
	$(RUN) env OM_SERVER_URL=http://localhost:8585/api $(CONTRACTS) apply

# -------------------------------------------------------------------- dbt
dbt-build: ## dbt build local (Trino em localhost:8088)
	cd $(DBT_DIR) && uvx --from dbt-core --with dbt-trino dbt build --profiles-dir .

dbt-parse: ## valida o projeto dbt sem conectar
	cd $(DBT_DIR) && uvx --from dbt-core --with dbt-trino dbt parse --profiles-dir .

trino: ## abre o CLI do Trino
	$(COMPOSE) exec trino trino --catalog lakehouse

# ------------------------------------------------------------------ dev
test: ## testes do gerador e das DAGs
	cd $(SYNTH) && uv run pytest -q
	uvx --with pyiceberg --with confluent-kafka pytest -q orchestration/airflow/tests
	cd services/dag-dispatcher && uv run pytest -q

lint: ## ruff no gerador e nas DAGs
	cd $(SYNTH) && uv run ruff check src tests && uv run ruff format --check src tests
	cd services/dag-dispatcher && uv run ruff check src tests
	uvx ruff check orchestration/airflow ingestion/airbyte catalog/openmetadata/scripts --line-length 120

.PHONY: platform-ops-migrate prometheus-reload
.PHONY: catalog-contracts-generate catalog-contracts-validate catalog-contracts-apply
.PHONY: help env up up-core up-catalog down nuke ps logs seed relay-once contracts airbyte-install airbyte-setup \
	dbt-build dbt-parse trino test lint
