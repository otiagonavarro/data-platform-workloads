{#- Estado corrente de crm.contacts (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='contact_id', tags=['crm', 'cdc', 'customer']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__contacts'),
    primary_key='contact_id',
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
