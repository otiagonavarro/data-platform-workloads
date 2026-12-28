{#-
  Consumer-aligned | velocidade do funil: uma linha por (oportunidade, estágio),
  derivada do log de eventos de domínio (stage_changed / closed_*), algo que o
  estado corrente do OLTP não consegue responder.
-#}
with events as (
    select opportunity_id, stage, event_time
    from {{ ref('crm_events__opportunity_events') }}
),

stage_entries as (
    select opportunity_id, stage, min(event_time) as entered_at
    from events
    group by 1, 2
),

sequenced as (
    select
        *,
        lead(entered_at) over (partition by opportunity_id order by entered_at) as exited_at,
        lead(stage) over (partition by opportunity_id order by entered_at) as next_stage
    from stage_entries
)

select
    opportunity_id,
    stage,
    next_stage,
    entered_at,
    exited_at,
    cast(date_diff('minute', entered_at, coalesce(exited_at, current_timestamp)) as double) / 1440 as days_in_stage,
    exited_at is null as is_current_stage
from sequenced
