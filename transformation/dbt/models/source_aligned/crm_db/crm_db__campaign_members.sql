{#- Estado corrente de crm.campaign_members (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='campaign_member_id', tags=['crm', 'cdc', 'marketing']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__campaign_members'),
    primary_key='campaign_member_id',
    columns=[
        ('campaign_member_id', 'varchar'),
        ('campaign_id', 'varchar'),
        ('lead_id', 'varchar'),
        ('contact_id', 'varchar'),
        ('status', 'varchar'),
        ('responded_at', 'timestamp(6) with time zone'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
