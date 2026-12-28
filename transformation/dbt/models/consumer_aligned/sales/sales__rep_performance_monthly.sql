{#- Consumer-aligned | performance mensal por vendedor (oportunidades fechadas). -#}
with closed as (
    select
        owner_id,
        cast(date_trunc('month', closed_at) as date) as month,
        is_won,
        amount,
        date_diff('day', created_at, closed_at) as cycle_days
    from {{ ref('crm_db__opportunities') }}
    where is_closed and not _is_deleted
)

select
    c.month,
    c.owner_id,
    u.full_name as owner_name,
    t.name as owner_team,
    count(*) as closed_opportunities,
    count_if(c.is_won) as won_opportunities,
    coalesce(sum(c.amount) filter (where c.is_won), 0) as won_amount,
    cast(count_if(c.is_won) as double) / count(*) as win_rate,
    avg(c.cycle_days) filter (where c.is_won) as avg_sales_cycle_days
from closed as c
left join {{ ref('crm_db__users') }} as u on u.user_id = c.owner_id
left join {{ ref('crm_db__teams') }} as t on t.team_id = u.team_id
group by 1, 2, 3, 4
