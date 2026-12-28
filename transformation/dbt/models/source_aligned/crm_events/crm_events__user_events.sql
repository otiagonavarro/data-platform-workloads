{#- Log tipado dos eventos de domínio do tópico crm.organization.user.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'organization']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__organization_user_v1'),
    columns=[
        ('user_id', 'varchar'),
        ('team_id', 'varchar'),
        ('full_name', 'varchar'),
        ('email', 'varchar'),
        ('role', 'varchar'),
        ('is_active', 'boolean'),
        ('hired_at', 'date'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
