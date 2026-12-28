{#-
  Reconciliação entre as duas fontes source-aligned: o último estágio visto no log
  de eventos deve bater com o estado CDC (tolerando eventos ainda não ingeridos).
-#}
{{ config(severity='warn') }}

with last_event as (
    select opportunity_id, stage
    from (
        select opportunity_id, stage,
               row_number() over (partition by opportunity_id order by event_time desc) as rn
        from {{ ref('crm_events__opportunity_events') }}
    )
    where rn = 1
)

select e.opportunity_id, e.stage as event_stage, s.stage as cdc_stage
from last_event as e
join {{ ref('crm_db__opportunities') }} as s on s.opportunity_id = e.opportunity_id
where e.stage <> s.stage
  and s.updated_at < current_timestamp - interval '1' hour
