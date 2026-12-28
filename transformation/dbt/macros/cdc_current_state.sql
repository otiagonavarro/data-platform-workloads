{#-
  Source-aligned a partir do CDC do Airbyte (landing append-only):
  mantém a última versão de cada registro (ordem por LSN) e marca deleções (soft delete).

  Tipos das colunas de metadados gravadas pelo destino S3 Data Lake (Iceberg):
    _airbyte_extracted_at bigint (epoch ms) · _ab_cdc_lsn double
    _ab_cdc_updated_at / _ab_cdc_deleted_at varchar ISO-8601 ('' quando ausente)
-#}
{% macro airbyte_extracted_at(column='_airbyte_extracted_at') -%}
    cast(from_unixtime_nanos(cast({{ column }} as bigint) * 1000000) as timestamp(6) with time zone)
{%- endmacro %}

{% macro cdc_current_state(source_relation, primary_key, columns) %}
with src as (
    select *
    from {{ source_relation }}
    {% if is_incremental() %}
    where {{ airbyte_extracted_at() }} > (
        select coalesce(max(_extracted_at), timestamp '1970-01-01 00:00:00 UTC') from {{ this }}
    )
    {% endif %}
),

ranked as (
    select
        *,
        row_number() over (
            partition by {{ primary_key }}
            order by _ab_cdc_lsn desc nulls last, _airbyte_extracted_at desc
        ) as _rn
    from src
)

select
    {%- for name, data_type in columns %}
    cast({{ name }} as {{ data_type }}) as {{ name }},
    {%- endfor %}
    nullif(_ab_cdc_deleted_at, '') is not null as _is_deleted,
    cast(_ab_cdc_lsn as bigint) as _cdc_lsn,
    cast(from_iso8601_timestamp_nanos(nullif(_ab_cdc_updated_at, '')) as timestamp(6) with time zone) as _cdc_updated_at,
    {{ airbyte_extracted_at() }} as _extracted_at
from ranked
where _rn = 1
{% endmacro %}
