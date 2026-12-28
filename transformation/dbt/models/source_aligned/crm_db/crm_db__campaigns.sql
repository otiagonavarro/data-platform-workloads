{#- Estado corrente de crm.campaigns (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='campaign_id', tags=['crm', 'cdc', 'marketing']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__campaigns'),
    primary_key='campaign_id',
    columns=[
        ('campaign_id', 'varchar'),
        ('name', 'varchar'),
        ('channel', 'varchar'),
        ('status', 'varchar'),
        ('budget', 'decimal(18,2)'),
        ('actual_cost', 'decimal(18,2)'),
        ('start_date', 'date'),
        ('end_date', 'date'),
        ('owner_id', 'varchar'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
