{#- Converte um escalar JSON (varchar) para o tipo Trino desejado. -#}
{% macro json_cast(expr, data_type) -%}
    {%- if 'timestamp' in data_type -%}
        cast(from_iso8601_timestamp_nanos({{ expr }}) as {{ data_type }})
    {%- elif data_type == 'date' -%}
        from_iso8601_date({{ expr }})
    {%- else -%}
        cast({{ expr }} as {{ data_type }})
    {%- endif -%}
{%- endmacro %}
