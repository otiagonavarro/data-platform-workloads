{#- Log tipado dos eventos de domínio do tópico crm.sales.opportunity_line_item.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'sales']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__sales_opportunity_line_item_v1'),
    columns=[
        ('line_item_id', 'varchar'),
        ('opportunity_id', 'varchar'),
        ('product_id', 'varchar'),
        ('quantity', 'integer'),
        ('unit_price', 'decimal(18,2)'),
        ('discount_pct', 'decimal(5,2)'),
        ('total_price', 'decimal(18,2)'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
