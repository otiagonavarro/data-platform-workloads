{#- Log tipado dos eventos de domínio do tópico crm.sales.opportunity.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'sales']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__sales_opportunity_v1'),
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
