-- The order of events in the log must match timestamp order (all ordering logic relies on seq).
select case_id from (
  select case_id, ts, lag(ts) over (partition by case_id order by seq) as prev_ts
  from "p2p"."main"."stg_events"
) where ts < prev_ts