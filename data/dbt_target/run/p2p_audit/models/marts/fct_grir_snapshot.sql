
    

    create  table
      "p2p"."main"."fct_grir_snapshot__dbt_tmp"
  
    
    as (
      -- Goods received, not invoiced (GR/IR) at each month end of 2018.
-- An item is in the accrual at date T if, using only events on or before the end of day T:
--   * it needs a goods receipt (3-way categories),
--   * it has a net goods receipt (receipts minus cancellations) > 0,
--   * no invoice receipt is booked yet (net of cancellations), and it is not deleted.
-- Amount = the item's net value: an UPPER-BOUND proxy, because partial deliveries cannot be
-- valued (the log has no quantities). Age = days since the first goods receipt.
with periods as (
    select cast(last_day(d) as date) as period_end
    from generate_series(date '2018-01-01', date '2018-12-31', interval 1 month) t(d)
),
ev as (
    select e.case_id, e.activity, e.ts
    from "p2p"."main"."stg_events" e
    where e.activity in ('Record Goods Receipt', 'Cancel Goods Receipt',
                         'Record Invoice Receipt', 'Cancel Invoice Receipt',
                         'Delete Purchase Order Item')
      and not e.bad_timestamp
),
per_item as (
    select
        p.period_end, ev.case_id,
        count(*) filter (where activity = 'Record Goods Receipt')       as gr,
        count(*) filter (where activity = 'Cancel Goods Receipt')       as gr_c,
        count(*) filter (where activity = 'Record Invoice Receipt')     as ir,
        count(*) filter (where activity = 'Cancel Invoice Receipt')     as ir_c,
        count(*) filter (where activity = 'Delete Purchase Order Item') as del,
        min(ts)  filter (where activity = 'Record Goods Receipt')       as first_gr_ts
    from periods p
    join ev on ev.ts < p.period_end + interval 1 day
    group by p.period_end, ev.case_id
)
select
    pi.period_end, pi.case_id, i.vendor, i.item_category,
    coalesce(i.po_value_eur, i.final_value_eur) as value_eur,
    pi.first_gr_ts,
    date_diff('day', cast(pi.first_gr_ts as date), pi.period_end) as age_days
from per_item pi
join "p2p"."main"."fct_item" i using (case_id)
where i.item_category in ('3-way match, invoice after GR', '3-way match, invoice before GR')
  and pi.gr - pi.gr_c > 0
  and pi.ir - pi.ir_c <= 0
  and pi.del = 0
    );
    
  