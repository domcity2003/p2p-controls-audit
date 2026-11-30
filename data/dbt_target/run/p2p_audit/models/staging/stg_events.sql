
  
  create view "p2p"."main"."stg_events__dbt_tmp" as (
    -- One row per event. Light typing and renaming only; nothing is dropped.
select
    case_id,
    seq,
    activity,
    ts,
    user_name,
    case when user_name = 'NONE' then 'none'
         when user_name like 'batch%' then 'batch'
         else 'human' end                               as user_type,
    net_worth_eur,
    -- The log has a handful of impossible dates (1948, 1993, ...). Flag, do not delete.
    (ts < timestamp '2017-01-01')                       as bad_timestamp
from "p2p"."main"."raw_events"
  );
