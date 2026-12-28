{#- Log tipado dos eventos de domínio do tópico crm.marketing.campaign.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'marketing']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__marketing_campaign_v1'),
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
