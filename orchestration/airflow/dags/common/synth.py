"""Execução do gerador sintético (crm-synth, services/synthetic-data-generator) a partir das DAGs.

O pacote é instalado num virtualenv isolado da imagem do Airflow (/opt/venvs/crm-synth).
"""

from __future__ import annotations

import os

CRM_SYNTH_BIN = os.getenv("CRM_SYNTH_BIN", "/opt/venvs/crm-synth/bin/crm-synth")


def crm_pg_dsn() -> str:
    user, password = os.environ["CRM_DB_USER"], os.environ["CRM_DB_PASSWORD"]
    return f"postgresql://{user}:{password}@postgres:5432/crm"


def stream_command(rate: float, duration_seconds: int, seed: int | None = None) -> list[str]:
    """Rajada de ações de negócio gravadas no OLTP (estado + crm.outbox na mesma transação)."""
    if rate <= 0 or duration_seconds <= 0:
        raise ValueError("rate e duration_seconds devem ser positivos")
    cmd = [CRM_SYNTH_BIN, "stream", "--sink", "postgres", "--rate", str(rate), "--duration", str(duration_seconds)]
    if seed is not None:
        cmd += ["--seed", str(seed)]
    return cmd


def relay_command() -> list[str]:
    """Esvazia o outbox no Redpanda e sai (idempotente: event_id)."""
    return [CRM_SYNTH_BIN, "relay", "--once"]


def parse_count(output: str, prefix: str) -> int:
    """Lê o total impresso pela CLI ('stream encerrado: N eventos', 'relay: N eventos publicados')."""
    for line in reversed(output.splitlines()):
        if line.startswith(prefix):
            return int(line[len(prefix):].split()[0])
    return 0
