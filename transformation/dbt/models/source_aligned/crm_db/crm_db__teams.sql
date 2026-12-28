{#- Estado corrente de crm.teams (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='team_id', tags=['crm', 'cdc', 'organization']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__teams'),
    primary_key='team_id',
    columns=[
        ('team_id', 'varchar'),
        ('name', 'varchar'),
        ('function', 'varchar'),
        ('region', 'varchar'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
