{#- Consumer-aligned | pipeline comercial: uma linha por oportunidade, pronta para BI/forecast. -#}
with opportunities as (
    select * from {{ ref('crm_db__opportunities') }} where not _is_deleted
),

line_items as (
    select
        li.opportunity_id,
        count(*) as line_items,
        sum(li.quantity) as total_quantity,
        array_join(array_agg(distinct p.family), ', ') as product_families
    from {{ ref('crm_db__opportunity_line_items') }} as li
    left join {{ ref('crm_db__products') }} as p on p.product_id = li.product_id
    where not li._is_deleted
    group by 1
)

select
    o.opportunity_id,
    o.name as opportunity_name,
    o.type as opportunity_type,
    o.stage,
    o.is_closed,
    o.is_won,
    o.loss_reason,
    o.amount,
    o.currency,
    o.probability,
    cast(o.amount * o.probability / 100 as decimal(18, 2)) as weighted_amount,
    o.expected_close_date,
    o.created_at,
    o.closed_at,
    date_diff('day', o.created_at, coalesce(o.closed_at, current_timestamp)) as age_days,
    (not o.is_closed and o.expected_close_date < current_date) as is_overdue,
    a.account_id,
    a.name as account_name,
    a.segment as account_segment,
    a.industry as account_industry,
    a.billing_state as account_state,
    u.user_id as owner_id,
    u.full_name as owner_name,
    t.name as owner_team,
    t.region as owner_region,
    c.campaign_id,
    c.name as campaign_name,
    c.channel as campaign_channel,
    coalesce(li.line_items, 0) as line_items,
    coalesce(li.total_quantity, 0) as total_quantity,
    li.product_families
from opportunities as o
left join {{ ref('crm_db__accounts') }} as a on a.account_id = o.account_id
left join {{ ref('crm_db__users') }} as u on u.user_id = o.owner_id
left join {{ ref('crm_db__teams') }} as t on t.team_id = u.team_id
left join {{ ref('crm_db__campaigns') }} as c on c.campaign_id = o.campaign_id
left join line_items as li on li.opportunity_id = o.opportunity_id
