{#- Consumer-aligned | funil e ROI por campanha (membros -> leads -> conversão -> receita). -#}
with members as (
    select
        campaign_id,
        count(*) as members,
        count_if(status in ('opened', 'clicked', 'responded')) as engaged_members,
        count_if(status = 'responded') as responses
    from {{ ref('crm_db__campaign_members') }} where not _is_deleted group by 1
),

leads as (
    select
        campaign_id,
        count(*) as leads,
        count_if(status in ('qualified', 'converted')) as qualified_leads,
        count_if(status = 'converted') as converted_leads
    from {{ ref('crm_db__leads') }}
    where campaign_id is not null and not _is_deleted
    group by 1
),

opps as (
    select
        campaign_id,
        count(*) as opportunities,
        count_if(is_won) as won_opportunities,
        coalesce(sum(amount) filter (where is_won), 0) as won_amount,
        coalesce(sum(amount) filter (where not is_closed), 0) as open_pipeline_amount
    from {{ ref('crm_db__opportunities') }}
    where campaign_id is not null and not _is_deleted
    group by 1
)

select
    c.campaign_id,
    c.name as campaign_name,
    c.channel,
    c.status,
    c.start_date,
    c.end_date,
    c.budget,
    c.actual_cost,
    coalesce(m.members, 0) as members,
    coalesce(m.engaged_members, 0) as engaged_members,
    coalesce(m.responses, 0) as responses,
    coalesce(l.leads, 0) as leads,
    coalesce(l.qualified_leads, 0) as qualified_leads,
    coalesce(l.converted_leads, 0) as converted_leads,
    coalesce(o.opportunities, 0) as opportunities,
    coalesce(o.won_opportunities, 0) as won_opportunities,
    coalesce(o.won_amount, 0) as won_amount,
    coalesce(o.open_pipeline_amount, 0) as open_pipeline_amount,
    cast(c.actual_cost as double) / nullif(l.leads, 0) as cost_per_lead,
    cast(l.converted_leads as double) / nullif(l.leads, 0) as lead_conversion_rate,
    (cast(o.won_amount as double) - cast(c.actual_cost as double)) / nullif(cast(c.actual_cost as double), 0) as roi
from {{ ref('crm_db__campaigns') }} as c
left join members as m on m.campaign_id = c.campaign_id
left join leads as l on l.campaign_id = c.campaign_id
left join opps as o on o.campaign_id = c.campaign_id
where not c._is_deleted
