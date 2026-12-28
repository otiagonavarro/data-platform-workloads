{#- Log tipado dos eventos de domínio do tópico crm.service.case.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'service']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__service_case_v1'),
    columns=[
        ('case_id', 'varchar'),
        ('case_number', 'varchar'),
        ('account_id', 'varchar'),
        ('contact_id', 'varchar'),
        ('owner_id', 'varchar'),
        ('subject', 'varchar'),
        ('description', 'varchar'),
        ('category', 'varchar'),
        ('priority', 'varchar'),
        ('status', 'varchar'),
        ('channel', 'varchar'),
        ('opened_at', 'timestamp(6) with time zone'),
        ('first_response_at', 'timestamp(6) with time zone'),
        ('resolved_at', 'timestamp(6) with time zone'),
        ('closed_at', 'timestamp(6) with time zone'),
        ('csat_score', 'integer'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
