{#- Log tipado dos eventos de domínio do tópico crm.organization.team.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'organization']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__organization_team_v1'),
    columns=[
        ('team_id', 'varchar'),
        ('name', 'varchar'),
        ('function', 'varchar'),
        ('region', 'varchar'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
