{#- Log tipado dos eventos de domínio do tópico crm.sales.lead.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'sales']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__sales_lead_v1'),
    columns=[
        ('lead_id', 'varchar'),
        ('first_name', 'varchar'),
        ('last_name', 'varchar'),
        ('email', 'varchar'),
        ('phone', 'varchar'),
        ('company_name', 'varchar'),
        ('job_title', 'varchar'),
        ('source', 'varchar'),
        ('status', 'varchar'),
        ('score', 'integer'),
        ('campaign_id', 'varchar'),
        ('owner_id', 'varchar'),
        ('converted_account_id', 'varchar'),
        ('converted_contact_id', 'varchar'),
        ('converted_opportunity_id', 'varchar'),
        ('converted_at', 'timestamp(6) with time zone'),
        ('disqualified_reason', 'varchar'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
