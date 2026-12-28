{#- Estado corrente de crm.orders (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='order_id', tags=['crm', 'cdc', 'sales']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__orders'),
    primary_key='order_id',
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
