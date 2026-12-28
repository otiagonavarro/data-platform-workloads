{#- Estado corrente de crm.leads (OLTP) a partir do CDC do Airbyte. GENERATED - ver docs/crm-domain-model.md -#}
{{ config(unique_key='lead_id', tags=['crm', 'cdc', 'sales']) }}

{{ cdc_current_state(
    source_relation=source('landing_crm_cdc', 'crm_cdc__leads'),
    primary_key='lead_id',
    columns=[
        ('lead_id', 'varchar'),
        ('first_name', 'varchar'),
        ('last_name', 'varchar'),
        ('email', 'varchar'),
        ('phone', 'varchar'),
        ('company_name', 'varchar'),
        ('job_title', 'varchar'),
        ('source', 'varchar'),
        ('status', 'varchar'),
        ('score', 'integer'),
        ('campaign_id', 'varchar'),
        ('owner_id', 'varchar'),
        ('converted_account_id', 'varchar'),
        ('converted_contact_id', 'varchar'),
        ('converted_opportunity_id', 'varchar'),
        ('converted_at', 'timestamp(6) with time zone'),
        ('disqualified_reason', 'varchar'),
        ('created_at', 'timestamp(6) with time zone'),
        ('updated_at', 'timestamp(6) with time zone')
    ]
) }}
