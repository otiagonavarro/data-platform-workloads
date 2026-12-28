{#- Consumer-aligned | visão 360 da conta (vendas, receita, atendimento, engajamento). -#}
with accounts as (
    select * from {{ ref('crm_db__accounts') }} where not _is_deleted
),

contacts as (
    select account_id, count(*) as contacts
    from {{ ref('crm_db__contacts') }} where not _is_deleted group by 1
),

opps as (
    select
        account_id,
        count_if(not is_closed) as open_opportunities,
        coalesce(sum(amount) filter (where not is_closed), 0) as open_pipeline_amount,
        count_if(is_won) as won_opportunities,
        coalesce(sum(amount) filter (where is_won), 0) as lifetime_won_amount,
        max(closed_at) filter (where is_won) as last_won_at
    from {{ ref('crm_db__opportunities') }} where not _is_deleted group by 1
),

orders as (
    select
        account_id,
        count(*) as orders,
        coalesce(sum(total_amount) filter (where status <> 'cancelled'), 0) as booked_revenue,
        max(booked_at) as last_order_at
    from {{ ref('crm_db__orders') }} where not _is_deleted group by 1
),

cases as (
    select
        account_id,
        count(*) as total_cases,
        count_if(status <> 'closed') as open_cases,
        count_if(status <> 'closed' and priority in ('high', 'urgent')) as open_critical_cases,
        avg(csat_score) as avg_csat
    from {{ ref('crm_db__cases') }} where not _is_deleted group by 1
),

activities as (
    select
        account_id,
        max(coalesce(completed_at, created_at)) as last_activity_at,
        count_if(completed_at >= current_timestamp - interval '90' day) as activities_last_90d
    from {{ ref('crm_db__activities') }}
    where account_id is not null and not _is_deleted
    group by 1
)

select
    a.account_id,
    a.name as account_name,
    a.industry,
    a.segment,
    a.status as account_status,
    a.billing_city,
    a.billing_state,
    a.employee_count,
    a.annual_revenue,
    u.full_name as owner_name,
    t.name as owner_team,
    coalesce(ct.contacts, 0) as contacts,
    coalesce(o.open_opportunities, 0) as open_opportunities,
    coalesce(o.open_pipeline_amount, 0) as open_pipeline_amount,
    coalesce(o.won_opportunities, 0) as won_opportunities,
    coalesce(o.lifetime_won_amount, 0) as lifetime_won_amount,
    o.last_won_at,
    coalesce(od.orders, 0) as orders,
    coalesce(od.booked_revenue, 0) as booked_revenue,
    od.last_order_at,
    coalesce(cs.total_cases, 0) as total_cases,
    coalesce(cs.open_cases, 0) as open_cases,
    coalesce(cs.open_critical_cases, 0) as open_critical_cases,
    cs.avg_csat,
    ac.last_activity_at,
    coalesce(ac.activities_last_90d, 0) as activities_last_90d,
    case
        when a.status = 'churned' then 'churned'
        when coalesce(cs.avg_csat, 5) < 3 or coalesce(cs.open_critical_cases, 0) >= 3 then 'at_risk'
        when ac.last_activity_at is null or ac.last_activity_at < current_timestamp - interval '60' day then 'disengaged'
        else 'healthy'
    end as health_status,
    a.created_at as account_created_at
from accounts as a
left join {{ ref('crm_db__users') }} as u on u.user_id = a.owner_id
left join {{ ref('crm_db__teams') }} as t on t.team_id = u.team_id
left join contacts as ct on ct.account_id = a.account_id
left join opps as o on o.account_id = a.account_id
left join orders as od on od.account_id = a.account_id
left join cases as cs on cs.account_id = a.account_id
left join activities as ac on ac.account_id = a.account_id
