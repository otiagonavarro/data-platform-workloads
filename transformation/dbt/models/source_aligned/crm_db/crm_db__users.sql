{#- Estado corrente de crm.users (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='user_id', tags=['crm', 'cdc', 'organization']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__users'),
    primary_key='user_id',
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
