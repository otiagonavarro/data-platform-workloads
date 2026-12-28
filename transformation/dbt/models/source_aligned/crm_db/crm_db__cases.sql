{#- Estado corrente de crm.cases (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='case_id', tags=['crm', 'cdc', 'service']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__cases'),
    primary_key='case_id',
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
