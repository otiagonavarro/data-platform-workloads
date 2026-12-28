{#- Estado corrente de crm.opportunity_line_items (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='line_item_id', tags=['crm', 'cdc', 'sales']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__opportunity_line_items'),
    primary_key='line_item_id',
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
