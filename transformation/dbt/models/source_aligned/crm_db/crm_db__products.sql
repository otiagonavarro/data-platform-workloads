{#- Estado corrente de crm.products (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='product_id', tags=['crm', 'cdc', 'product']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__products'),
    primary_key='product_id',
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
