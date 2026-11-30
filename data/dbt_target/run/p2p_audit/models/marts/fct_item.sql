
    

    create  table
      "p2p"."main"."fct_item__dbt_tmp"
  
    
    as (
      -- One row per PO item with the facts the control tests need.
-- All ordering uses `seq`, the position in the event log (the log is chronological per item;
-- a dbt test asserts this).
with e as (
    select * from "p2p"."main"."stg_events"
),
agg as (
    select
        case_id,
        min(ts)  filter (where activity = 'Create Purchase Order Item')   as po_create_ts,
        min(seq) filter (where activity = 'Create Purchase Order Item')   as po_create_seq,
        min(ts)  filter (where activity = 'Vendor creates invoice')       as first_vendor_invoice_ts,
        min(ts)  filter (where activity = 'Record Goods Receipt')         as first_gr_ts,
        min(seq) filter (where activity = 'Record Goods Receipt')         as first_gr_seq,
        min(ts)  filter (where activity = 'Record Invoice Receipt')       as first_ir_ts,
        min(seq) filter (where activity = 'Record Invoice Receipt')       as first_ir_seq,
        min(ts)  filter (where activity = 'Clear Invoice')                as first_clear_ts,
        max(ts)  filter (where activity = 'Clear Invoice')                as last_clear_ts,
        count(*) filter (where activity = 'Record Goods Receipt')         as n_gr,
        count(*) filter (where activity = 'Cancel Goods Receipt')         as n_gr_cancel,
        count(*) filter (where activity = 'Record Invoice Receipt')       as n_ir,
        count(*) filter (where activity = 'Cancel Invoice Receipt')       as n_ir_cancel,
        count(*) filter (where activity = 'Clear Invoice')                as n_clear,
        count(*) filter (where activity = 'Change Price')                 as n_change_price,
        count(*) filter (where activity = 'Change Quantity')              as n_change_qty,
        count(*) filter (where activity = 'Delete Purchase Order Item')   as n_deleted,
        count(*)                                                          as n_events,
        bool_or(bad_timestamp)                                            as has_bad_timestamp,
        min(net_worth_eur)                                                as min_value_eur,
        max(net_worth_eur)                                                as max_value_eur,
        arg_min(net_worth_eur, seq) filter (where activity = 'Create Purchase Order Item') as po_value_eur,
        arg_max(net_worth_eur, seq)                                       as final_value_eur,
        arg_min(net_worth_eur, seq) filter (where activity = 'Record Invoice Receipt')     as value_at_first_ir_eur,
        -- people (human users only: 'NONE' and batch_xx are not people)
        list_distinct(list(user_name) filter (where activity = 'Create Purchase Order Item' and user_type = 'human')) as po_users,
        list_distinct(list(user_name) filter (where activity = 'Record Goods Receipt'       and user_type = 'human')) as gr_users,
        list_distinct(list(user_name) filter (where activity = 'Record Invoice Receipt'     and user_type = 'human')) as ir_users,
        list_distinct(list(user_name) filter (where activity = 'Clear Invoice'              and user_type = 'human')) as clear_users
    from e
    group by case_id
),
post_commit as (
    -- price / quantity changes that happen after the first goods or invoice receipt
    select
        e.case_id,
        count(*) filter (where e.activity = 'Change Price')    as n_price_chg_after_commit,
        count(*) filter (where e.activity = 'Change Quantity') as n_qty_chg_after_commit
    from e
    join agg a using (case_id)
    where e.activity in ('Change Price', 'Change Quantity')
      and e.seq > least(coalesce(a.first_gr_seq, 1000000), coalesce(a.first_ir_seq, 1000000))
    group by e.case_id
)
select
    c.*,
    a.* exclude (case_id),
    coalesce(p.n_price_chg_after_commit, 0) as n_price_chg_after_commit,
    coalesce(p.n_qty_chg_after_commit, 0)   as n_qty_chg_after_commit,
    (a.n_gr - a.n_gr_cancel)                as net_gr_count,
    (a.n_ir - a.n_ir_cancel)                as net_ir_count
from "p2p"."main"."stg_cases" c
join agg a using (case_id)
left join post_commit p using (case_id)
    );
    
  