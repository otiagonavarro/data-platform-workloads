{#- Log tipado dos eventos de domínio do tópico crm.product.product.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'product']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__product_product_v1'),
    columns=[
        ('product_id', 'varchar'),
        ('sku', 'varchar'),
        ('name', 'varchar'),
        ('family', 'varchar'),
        ('unit_price', 'decimal(18,2)'),
        ('currency', 'varchar'),
        ('billing_period', 'varchar'),
        ('is_active', 'boolean'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
