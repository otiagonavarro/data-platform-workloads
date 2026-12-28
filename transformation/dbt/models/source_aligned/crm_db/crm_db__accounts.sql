{#- Estado corrente de crm.accounts (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='account_id', tags=['crm', 'cdc', 'customer']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__accounts'),
    primary_key='account_id',
    columns=[
        ('account_id', 'varchar'),
        ('name', 'varchar'),
        ('tax_id', 'varchar'),
        ('industry', 'varchar'),
        ('segment', 'varchar'),
        ('employee_count', 'integer'),
        ('annual_revenue', 'decimal(18,2)'),
        ('website', 'varchar'),
        ('billing_city', 'varchar'),
        ('billing_state', 'varchar'),
        ('billing_country', 'varchar'),
        ('owner_id', 'varchar'),
        ('status', 'varchar'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
