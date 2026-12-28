{#- Log tipado dos eventos de domínio do tópico crm.engagement.activity.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'engagement']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__engagement_activity_v1'),
    columns=[
        ('activity_id', 'varchar'),
        ('activity_type', 'varchar'),
        ('subject', 'varchar'),
        ('related_entity', 'varchar'),
        ('related_id', 'varchar'),
        ('account_id', 'varchar'),
        ('contact_id', 'varchar'),
        ('owner_id', 'varchar'),
        ('status', 'varchar'),
        ('due_at', 'timestamp(6) with time zone'),
        ('completed_at', 'timestamp(6) with time zone'),
        ('duration_minutes', 'integer'),
        ('outcome', 'varchar'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
