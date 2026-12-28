{#-
  Source-aligned a partir dos eventos de domínio (landing com payload cru):
  deduplica por event_id (at-least-once) e tipa o snapshot `data` do envelope.
-#}
{% macro typed_event_log(source_relation, columns) %}
with src as (
    select *
    from {{ source_relation }}
    {% if is_incremental() %}
    where ingested_at > (
        select coalesce(max(_ingested_at), timestamp '1970-01-01 00:00:00 UTC') from {{ this }}
    )
    {% endif %}
),

dedup as (
    select *, row_number() over (partition by event_id order by ingested_at, kafka_offset) as _rn
    from src
    where event_id is not null
)

select
    event_id,
    event_type,
    element_at(split(event_type, '.'), -1) as event_action,
    json_extract_scalar(payload, '$.operation') as operation,
    cast(event_time as timestamp(6) with time zone) as event_time,
    {%- for name, data_type in columns %}
    {{ json_cast("json_extract_scalar(payload, '$.data." ~ name ~ "')", data_type) }} as {{ name }},
    {%- endfor %}
    kafka_topic as _kafka_topic,
    kafka_partition as _kafka_partition,
    kafka_offset as _kafka_offset,
    cast(ingested_at as timestamp(6) with time zone) as _ingested_at
from dedup
where _rn = 1
{% endmacro %}
