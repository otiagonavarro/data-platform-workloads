{#- Estado corrente de crm.activities (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='activity_id', tags=['crm', 'cdc', 'engagement']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__activities'),
    primary_key='activity_id',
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
