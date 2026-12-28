{#- Log tipado dos eventos de domínio do tópico crm.sales.order.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'sales']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__sales_order_v1'),
    columns=[
        ('order_id', 'varchar'),
        ('order_number', 'varchar'),
        ('account_id', 'varchar'),
        ('opportunity_id', 'varchar'),
        ('status', 'varchar'),
        ('total_amount', 'decimal(18,2)'),
        ('currency', 'varchar'),
        ('booked_at', 'timestamp(6) with time zone'),
        ('activated_at', 'timestamp(6) with time zone'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
