{#- Log tipado dos eventos de domínio do tópico crm.marketing.campaign_member.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'marketing']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__marketing_campaign_member_v1'),
    columns=[
        ('campaign_member_id', 'varchar'),
        ('campaign_id', 'varchar'),
        ('lead_id', 'varchar'),
        ('contact_id', 'varchar'),
        ('status', 'varchar'),
        ('responded_at', 'timestamp(6) with time zone'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
