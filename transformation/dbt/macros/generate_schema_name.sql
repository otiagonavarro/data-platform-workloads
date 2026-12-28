{#- Usa o nome da camada exatamente como configurado (landing/source_aligned/consumer_aligned). -#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ (custom_schema_name or target.schema) | trim }}
{%- endmacro %}
