{#- Consumer-aligned | SLA de atendimento (primeira resposta e resolução) por chamado. -#}
with cases as (
    select
        *,
        case priority when 'urgent' then 60 when 'high' then 240 when 'medium' then 480 else 1440 end
            as sla_first_response_minutes,
        case priority when 'urgent' then 8 when 'high' then 24 when 'medium' then 72 else 120 end
            as sla_resolution_hours
    from {{ ref('crm_db__cases') }}
    where not _is_deleted
)

select
    c.case_id,
    c.case_number,
    c.account_id,
    a.name as account_name,
    a.segment as account_segment,
    c.owner_id,
    u.full_name as owner_name,
    c.category,
    c.priority,
    c.channel,
    c.status,
    c.opened_at,
    c.first_response_at,
    c.resolved_at,
    c.closed_at,
    c.csat_score,
    c.sla_first_response_minutes,
    c.sla_resolution_hours,
    date_diff('minute', c.opened_at, c.first_response_at) as first_response_minutes,
    cast(date_diff('minute', c.opened_at, c.resolved_at) as double) / 60 as resolution_hours,
    date_diff('minute', c.opened_at, coalesce(c.first_response_at, current_timestamp))
        > c.sla_first_response_minutes as is_first_response_sla_breached,
    date_diff('minute', c.opened_at, coalesce(c.resolved_at, current_timestamp))
        > c.sla_resolution_hours * 60 as is_resolution_sla_breached
from cases as c
left join {{ ref('crm_db__accounts') }} as a on a.account_id = c.account_id
left join {{ ref('crm_db__users') }} as u on u.user_id = c.owner_id
