{#- Estado corrente de crm.opportunities (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='opportunity_id', tags=['crm', 'cdc', 'sales']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__opportunities'),
    primary_key='opportunity_id',
    columns=[
        ('opportunity_id', 'varchar'),
        ('account_id', 'varchar'),
        ('primary_contact_id', 'varchar'),
        ('owner_id', 'varchar'),
        ('campaign_id', 'varchar'),
        ('name', 'varchar'),
        ('type', 'varchar'),
        ('stage', 'varchar'),
        ('amount', 'decimal(18,2)'),
        ('currency', 'varchar'),
        ('probability', 'integer'),
        ('expected_close_date', 'date'),
        ('closed_at', 'timestamp(6) with time zone'),
        ('is_closed', 'boolean'),
        ('is_won', 'boolean'),
        ('loss_reason', 'varchar'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
