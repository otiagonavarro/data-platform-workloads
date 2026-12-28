{#- Log tipado dos eventos de domínio do tópico crm.customer.contact.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'customer']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__customer_contact_v1'),
    columns=[
        ('contact_id', 'varchar'),
        ('account_id', 'varchar'),
        ('first_name', 'varchar'),
        ('last_name', 'varchar'),
        ('email', 'varchar'),
        ('phone', 'varchar'),
        ('job_title', 'varchar'),
        ('is_primary', 'boolean'),
        ('owner_id', 'varchar'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
