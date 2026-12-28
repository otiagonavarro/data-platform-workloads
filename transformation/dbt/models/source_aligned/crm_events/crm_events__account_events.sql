{#- Log tipado dos eventos de domínio do tópico crm.customer.account.v1. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='event_id', tags=['crm', 'events', 'customer']) }}

{{ typed_event_log(
    source_relation=source('landing_crm_events', 'crm_events__customer_account_v1'),
    columns=[
        ('account_id', 'varchar'),
        ('name', 'varchar'),
        ('tax_id', 'varchar'),
        ('industry', 'varchar'),
        ('segment', 'varchar'),
        ('employee_count', 'integer'),
        ('annual_revenue', 'decimal(18,2)'),
        ('website', 'varchar'),
        ('billing_city', 'varchar'),
        ('billing_state', 'varchar'),
        ('billing_country', 'varchar'),
        ('owner_id', 'varchar'),
        ('status', 'varchar'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
