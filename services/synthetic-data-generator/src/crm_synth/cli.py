"""CLI: crm-synth seed | stream | relay | contracts export."""

from __future__ import annotations

import random
import time
from datetime import UTC, datetime, timedelta
from enum import Enum
from pathlib import Path

import typer
import yaml

from crm_synth.clock import Clock
from crm_synth.events import Envelope
from crm_synth.registry import ENTITIES
from crm_synth.sinks import load_state, make_sink, relay_outbox
from crm_synth.world import SCALES, CrmWorld

app = typer.Typer(no_args_is_help=True, help="Gerador de dados sintéticos de CRM")
contracts = typer.Typer(help="Contratos (JSON Schema) dos eventos")
app.add_typer(contracts, name="contracts")


class SinkKind(str, Enum):
    postgres = "postgres"
    kafka = "kafka"
    jsonl = "jsonl"


class Scale(str, Enum):
    xs = "xs"
    small = "small"
    medium = "medium"
    large = "large"


@app.command()
def seed(
    scale: Scale = Scale.small,
    days: int = typer.Option(180, help="Janela de histórico simulada"),
    sink: SinkKind = SinkKind.jsonl,
    seed: int | None = typer.Option(42, help="Semente para reprodutibilidade"),
    batch: int = typer.Option(200, help="Mudanças por transação/flush"),
) -> None:
    """Gera um histórico completo com relógio simulado (backfill)."""
    start = datetime.now(UTC) - timedelta(days=days)
    clock = Clock(start=start)
    world = CrmWorld(clock, seed=seed)
    out = make_sink(sink.value)
    n_actions = SCALES[scale.value]["actions"]
    step_s = days * 86_400 / n_actions
    rng = random.Random(seed)
    buffer = world.bootstrap(scale.value)
    total = 0
    try:
        for i in range(n_actions):
            clock.advance(rng.expovariate(1 / step_s))
            buffer.extend(world.step())
            if len(buffer) >= batch:
                out.write(buffer)
                total += len(buffer)
                buffer = []
            if i and i % 5000 == 0:
                typer.echo(f"  {i}/{n_actions} ações, {total} eventos, relógio={clock.now():%Y-%m-%d}")
        if buffer:
            out.write(buffer)
            total += len(buffer)
    finally:
        out.close()
    typer.echo(f"seed concluído: {total} eventos ({scale.value}, {days} dias, sink={sink.value})")


@app.command()
def stream(
    rate: float = typer.Option(5.0, help="Ações de negócio por segundo"),
    sink: SinkKind = SinkKind.kafka,
    scale: Scale = typer.Option(Scale.small, help="Escala do bootstrap quando não há estado"),
    duration: int = typer.Option(0, help="Segundos (0 = infinito)"),
    seed: int | None = None,
) -> None:
    """Gera eventos em tempo real. Com sink=postgres retoma o estado do OLTP."""
    world = CrmWorld(Clock(), seed=seed)
    out = make_sink(sink.value)
    if sink is SinkKind.postgres:
        world.restore(load_state())  # type: ignore
    if world.is_empty:
        typer.echo("estado vazio: executando bootstrap")
        out.write(world.bootstrap(scale.value))
    started, total = time.monotonic(), 0
    try:
        while not duration or time.monotonic() - started < duration:
            tick = time.monotonic()
            changes = []
            for _ in range(max(1, int(rate))):
                changes.extend(world.step())
            out.write(changes)
            total += len(changes)
            time.sleep(max(0.0, 1.0 - (time.monotonic() - tick)))
    except KeyboardInterrupt:
        pass
    finally:
        out.close()
        typer.echo(f"stream encerrado: {total} eventos")


@app.command()
def relay(
    batch_size: int = 500,
    interval: float = 1.0,
    once: bool = typer.Option(False, help="Esvazia o outbox e sai"),
) -> None:
    """Publica o transactional outbox (crm.outbox) no Redpanda."""
    n = relay_outbox(batch_size=batch_size, interval=interval, once=once)
    typer.echo(f"relay: {n} eventos publicados")


@contracts.command("export")
def export_contracts(out: Path = typer.Option(Path("contracts/events"), help="Diretório de saída")) -> None:
    """Exporta o JSON Schema (envelope + data) de cada tópico, serializado em YAML."""
    for old in out.rglob("*.schema.json"):
        old.unlink()
    for spec in ENTITIES:
        schema = Envelope[spec.model].model_json_schema()
        schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": spec.schema_id,
            **schema,
            "title": spec.topic,
        }
        path = out / spec.domain / f"{spec.name}.v1.schema.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        header = (
            f"# Contrato do tópico {spec.topic} (JSON Schema 2020-12 em YAML).\n"
            "# GERADO por `crm-synth contracts export` — não edite à mão.\n"
        )
        path.write_text(header + yaml.safe_dump(schema, sort_keys=False, allow_unicode=True, width=120))
        typer.echo(f"  {path}")


if __name__ == "__main__":
    app()
