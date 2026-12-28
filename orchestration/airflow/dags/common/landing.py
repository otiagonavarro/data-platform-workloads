"""Ingestão Redpanda -> landing (Iceberg).

A landing é append-only e guarda a mensagem crua (envelope CloudEvents como JSON)
+ metadados de transporte. Tipagem e deduplicação acontecem no source-aligned (dbt).
Semântica at-least-once: offsets só são comitados após o commit Iceberg;
duplicatas são removidas por event_id no source-aligned.
"""


from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import time
import uuid
from collections import defaultdict
from datetime import UTC, datetime

log = logging.getLogger(__name__)

LANDING_NAMESPACE = "landing"


def catalog():
    from pyiceberg.catalog import load_catalog  # type: ignore

    return load_catalog(
        "lakehouse",
        type="rest",
        uri=os.environ["ICEBERG_CATALOG_URI"],
        warehouse=os.environ["ICEBERG_WAREHOUSE"],
        **{
            "s3.endpoint": os.environ["S3_ENDPOINT"],
            "s3.access-key-id": os.environ["S3_ACCESS_KEY"],
            "s3.secret-access-key": os.environ["S3_SECRET_KEY"],
            "s3.region": os.environ["S3_REGION"],
            "s3.path-style-access": "true",
        },
    )


def landing_schema():
    from pyiceberg.schema import Schema  # type: ignore
    from pyiceberg.types import (  # type: ignore
        IntegerType,
        LongType,
        NestedField,
        StringType,
        TimestamptzType,
    )

    return Schema(
        NestedField(1, "event_id", StringType(), required=False),
        NestedField(2, "event_type", StringType(), required=False),
        NestedField(3, "event_source", StringType(), required=False),
        NestedField(4, "event_subject", StringType(), required=False),
        NestedField(5, "event_time", TimestamptzType(), required=False),
        NestedField(6, "data_schema", StringType(), required=False),
        NestedField(7, "payload", StringType(), required=False, doc="mensagem crua (envelope CloudEvents JSON)"),
        NestedField(8, "kafka_topic", StringType(), required=False),
        NestedField(9, "kafka_partition", IntegerType(), required=False),
        NestedField(10, "kafka_offset", LongType(), required=False),
        NestedField(11, "kafka_timestamp", TimestamptzType(), required=False),
        NestedField(12, "ingested_at", TimestamptzType(), required=False),
        NestedField(13, "batch_id", StringType(), required=False),
    )


def table_name_for(topic: str) -> str:
    """crm.sales.opportunity.v1 -> crm_events__sales_opportunity_v1"""
    system, domain, entity, version = topic.split(".")
    return f"{system}_events__{domain}_{entity}_{version}"


def ensure_table(cat, name: str):
    from pyiceberg.exceptions import NamespaceAlreadyExistsError, NoSuchTableError  # type: ignore
    from pyiceberg.partitioning import PartitionField, PartitionSpec  # type: ignore
    from pyiceberg.transforms import DayTransform  # type: ignore

    with contextlib.suppress(NamespaceAlreadyExistsError):
        cat.create_namespace(LANDING_NAMESPACE)
    ident = (LANDING_NAMESPACE, name)
    try:
        return cat.load_table(ident)
    except NoSuchTableError:
        spec = PartitionSpec(PartitionField(source_id=12, field_id=1000, transform=DayTransform(), name="ingested_day"))
        return cat.create_table(ident, schema=landing_schema(), partition_spec=spec,
                                properties={"write.parquet.compression-codec": "zstd", "layer": "landing"})


def _row(msg, ingested_at: datetime, batch_id: str) -> dict:
    raw = msg.value().decode("utf-8")
    try:
        env = json.loads(raw)
    except json.JSONDecodeError:
        env = {}
    _, ts_ms = msg.timestamp()
    event_time = env.get("time")
    return {
        "event_id": env.get("id"),
        "event_type": env.get("type"),
        "event_source": env.get("source"),
        "event_subject": env.get("subject"),
        "event_time": datetime.fromisoformat(event_time) if event_time else None,
        "data_schema": env.get("dataschema"),
        "payload": raw,
        "kafka_topic": msg.topic(),
        "kafka_partition": msg.partition(),
        "kafka_offset": msg.offset(),
        "kafka_timestamp": datetime.fromtimestamp(ts_ms / 1000, UTC) if ts_ms and ts_ms > 0 else None,
        "ingested_at": ingested_at,
        "batch_id": batch_id,
    }


def ingest_kafka_to_landing(topic_pattern: str = r"^crm\.[a-z_]+\.[a-z_]+\.v\d+$", max_messages: int = 500_000,
                            max_seconds: float = 300.0, group_id: str = "lakehouse-landing") -> dict[str, int]:
    """Consome cada partição do offset comitado até o high watermark capturado no início.

    Com produtores contínuos o lote tem fim bem definido; o restante fica para a próxima execução.
    """
    import pyarrow as pa
    from confluent_kafka import Consumer, KafkaError, TopicPartition  # type: ignore

    consumer = Consumer({
        "bootstrap.servers": os.environ["KAFKA_BOOTSTRAP_SERVERS"],
        "group.id": group_id,
        "enable.auto.commit": False,
        "auto.offset.reset": "earliest",
    })
    try:
        metadata = consumer.list_topics(timeout=15)
        topics = sorted(t for t in metadata.topics if re.match(topic_pattern, t))
        partitions = [TopicPartition(t, p) for t in topics for p in metadata.topics[t].partitions]
        if not partitions:
            log.warning("nenhum tópico encontrado para %s", topic_pattern)
            return {}

        targets: dict[tuple[str, int], int] = {}
        assignment = []
        for tp in consumer.committed(partitions, timeout=15):
            low, high = consumer.get_watermark_offsets(TopicPartition(tp.topic, tp.partition), timeout=10)
            start = tp.offset if tp.offset >= 0 else low
            if start < high:
                targets[(tp.topic, tp.partition)] = high
                assignment.append(TopicPartition(tp.topic, tp.partition, start))
        if not assignment:
            log.info("sem mensagens novas")
            return {}
        consumer.assign(assignment)
        log.info("consumindo %d partições até o high watermark", len(assignment))

        batch_id, ingested_at = str(uuid.uuid4()), datetime.now(UTC)
        rows: dict[str, list[dict]] = defaultdict(list)
        next_offsets: dict[tuple[str, int], int] = {}
        remaining = set(targets)
        total, started = 0, time.monotonic()
        while remaining and total < max_messages and time.monotonic() - started < max_seconds:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                if msg.error().code() != KafkaError._PARTITION_EOF:
                    raise RuntimeError(msg.error())
                continue
            key = (msg.topic(), msg.partition())
            rows[msg.topic()].append(_row(msg, ingested_at, batch_id))
            next_offsets[key] = msg.offset() + 1
            total += 1
            if next_offsets[key] >= targets.get(key, 0):
                remaining.discard(key)

        cat = catalog()
        schema = landing_schema().as_arrow()
        stats = {}
        for topic, topic_rows in rows.items():
            table = ensure_table(cat, table_name_for(topic))
            table.append(pa.Table.from_pylist(topic_rows, schema=schema))
            stats[topic] = len(topic_rows)
            log.info("landing.%s += %d linhas", table_name_for(topic), len(topic_rows))
        if next_offsets:  # só depois de todos os commits Iceberg (at-least-once)
            consumer.commit(offsets=[TopicPartition(t, p, o) for (t, p), o in next_offsets.items()],
                            asynchronous=False)
        return stats
    finally:
        consumer.close()
