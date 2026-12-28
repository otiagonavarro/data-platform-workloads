"""Destinos das mudanças: Postgres (OLTP + outbox), Kafka/Redpanda e JSONL."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Protocol

import orjson  # type: ignore
from pydantic import BaseModel

from crm_synth.events import Change, to_envelope
from crm_synth.registry import ENTITIES, EntitySpec

DEFAULT_PG_DSN = "postgresql://crm_app:crm_app@localhost:5432/crm"
DEFAULT_KAFKA = "localhost:19092"


def pg_dsn() -> str:
    return os.getenv("CRM_PG_DSN", DEFAULT_PG_DSN)


def kafka_bootstrap() -> str:
    return os.getenv("KAFKA_BOOTSTRAP_SERVERS", DEFAULT_KAFKA)


class Sink(Protocol):
    def write(self, changes: list[Change]) -> None: ...
    def close(self) -> None: ...


# --------------------------------------------------------------------- JSONL
class JsonlSink:
    def __init__(self, out_dir: str | Path | None = None) -> None:
        self.out = Path(out_dir or os.getenv("SYNTH_OUTPUT_DIR", "out"))
        self.out.mkdir(parents=True, exist_ok=True)
        self._fh: dict[str, object] = {}

    def write(self, changes: list[Change]) -> None:
        for ch in changes:
            topic = ch.spec.topic
            fh = self._fh.get(topic) or self._fh.setdefault(topic, (self.out / f"{topic}.jsonl").open("ab"))
            fh.write(orjson.dumps(to_envelope(ch)) + b"\n")  # type: ignore

    def close(self) -> None:
        for fh in self._fh.values():
            fh.close()  # type: ignore


# --------------------------------------------------------------------- Kafka
def ensure_topics(bootstrap: str, partitions: int = 3, replication: int = 1) -> None:
    from confluent_kafka.admin import AdminClient, NewTopic  # type: ignore

    admin = AdminClient({"bootstrap.servers": bootstrap})
    existing = set(admin.list_topics(timeout=10).topics)
    new = [NewTopic(s.topic, partitions, replication) for s in ENTITIES if s.topic not in existing]
    for _topic, fut in admin.create_topics(new).items() if new else []:
        try:
            fut.result()
        except Exception as exc:  # noqa: BLE001 - corrida com outro processo criando o tópico
            if "TOPIC_ALREADY_EXISTS" not in str(exc):
                raise


class KafkaPublisher:
    def __init__(self, bootstrap: str | None = None) -> None:
        from confluent_kafka import Producer  # type: ignore

        self.bootstrap = bootstrap or kafka_bootstrap()
        ensure_topics(self.bootstrap)
        self.producer = Producer(
            {
                "bootstrap.servers": self.bootstrap,
                "enable.idempotence": True,
                "compression.type": "zstd",
                "linger.ms": 50,
            }
        )
        self._errors: list[str] = []

    def _on_delivery(self, err, _msg) -> None:
        if err is not None:
            self._errors.append(str(err))

    def publish(self, topic: str, key: str, value: bytes, headers: dict[str, str] | None = None) -> None:
        while True:
            try:
                self.producer.produce(topic, key=key, value=value, headers=headers, on_delivery=self._on_delivery)
                break
            except BufferError:
                self.producer.poll(0.5)
        self.producer.poll(0)

    def flush(self) -> None:
        self.producer.flush(30)
        if self._errors:
            errors, self._errors = self._errors, []
            raise RuntimeError(f"falha ao publicar {len(errors)} mensagens: {errors[:3]}")


class KafkaSink:
    def __init__(self, bootstrap: str | None = None) -> None:
        self.pub = KafkaPublisher(bootstrap)

    def write(self, changes: list[Change]) -> None:
        for ch in changes:
            env = to_envelope(ch)
            self.pub.publish(ch.spec.topic, ch.key, orjson.dumps(env), {"ce_type": env["type"], "ce_id": env["id"]})
        self.pub.flush()

    def close(self) -> None:
        self.pub.flush()


# ------------------------------------------------------------------ Postgres
def _upsert_sql(spec: EntitySpec) -> str:
    cols = list(spec.model.model_fields)
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in cols if c != spec.pk)
    return (
        f"INSERT INTO crm.{spec.table} ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))}) "
        f"ON CONFLICT ({spec.pk}) DO UPDATE SET {updates}"
    )


OUTBOX_SQL = "INSERT INTO crm.outbox (event_id, topic, message_key, payload) VALUES (%s, %s, %s, %s)"


class PostgresSink:
    """Grava o estado no OLTP e o evento no outbox na MESMA transação."""

    def __init__(self, dsn: str | None = None) -> None:
        import psycopg  # type: ignore

        self.conn = psycopg.connect(dsn or pg_dsn())
        self._sql = {s.name: _upsert_sql(s) for s in ENTITIES}

    def write(self, changes: list[Change]) -> None:
        from psycopg.types.json import Jsonb  # type: ignore

        with self.conn.transaction(), self.conn.cursor() as cur:
            for ch in changes:
                values = [getattr(ch.entity, c) for c in ch.spec.model.model_fields]
                cur.execute(self._sql[ch.spec.name], values)
                env = to_envelope(ch)
                cur.execute(OUTBOX_SQL, (env["id"], ch.spec.topic, ch.key, Jsonb(env)))

    def close(self) -> None:
        self.conn.close()


def load_state(dsn: str | None = None) -> dict[str, list[BaseModel]]:
    """Lê o OLTP para retomar a simulação de onde parou."""
    import psycopg  # type: ignore
    from psycopg.rows import dict_row  # type: ignore

    rows: dict[str, list[BaseModel]] = {}
    with psycopg.connect(dsn or pg_dsn(), row_factory=dict_row) as conn:
        for spec in ENTITIES:
            if spec.name in ("campaign_member", "opportunity_line_item"):
                continue
            cols = ", ".join(spec.model.model_fields)
            rows[spec.name] = [
                spec.model.model_validate(r) for r in conn.execute(f"SELECT {cols} FROM crm.{spec.table}")
            ]
    return rows


def relay_outbox(
    dsn: str | None = None,
    bootstrap: str | None = None,
    batch_size: int = 500,
    interval: float = 1.0,
    once: bool = False,
) -> int:
    """Publica eventos pendentes do outbox no Redpanda (at-least-once)."""
    import psycopg  # type: ignore

    pub = KafkaPublisher(bootstrap)
    total = 0
    with psycopg.connect(dsn or pg_dsn()) as conn:
        while True:
            with conn.transaction():
                batch = conn.execute(
                    "SELECT id, topic, message_key, payload FROM crm.outbox WHERE published_at IS NULL "
                    "ORDER BY id LIMIT %s FOR UPDATE SKIP LOCKED",
                    (batch_size,),
                ).fetchall()
                for _id, topic, key, payload in batch:
                    pub.publish(topic, key, orjson.dumps(payload), {"ce_type": payload["type"], "ce_id": payload["id"]})
                pub.flush()
                if batch:
                    conn.execute(
                        "UPDATE crm.outbox SET published_at = now() WHERE id = ANY(%s)", ([b[0] for b in batch],)
                    )
            total += len(batch)
            if once and len(batch) < batch_size:
                return total
            if len(batch) < batch_size:
                time.sleep(interval)


def make_sink(kind: str) -> Sink:
    return {"postgres": PostgresSink, "kafka": KafkaSink, "jsonl": JsonlSink}[kind]()
