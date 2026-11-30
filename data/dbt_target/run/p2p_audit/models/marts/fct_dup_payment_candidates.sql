
    

    create  table
      "p2p"."main"."fct_dup_payment_candidates__dbt_tmp"
  
    
    as (
      -- Candidate duplicate payments: same vendor, same item value, cleared within N days of each
-- other, on DIFFERENT purchasing documents. These are candidates for review, not confirmed
-- duplicates (equal values can be legitimate repeat orders). days_apart = 0 mostly means one
-- payment run clearing several POs together; the analysis keeps only days_apart >= 1.
with pay as (
    select case_id, purchasing_document, vendor, first_clear_ts,
           coalesce(po_value_eur, final_value_eur) as value_eur
    from "p2p"."main"."fct_item"
    where first_clear_ts is not null
      and coalesce(po_value_eur, final_value_eur) > 0
      and not has_bad_timestamp
)
select
    a.case_id, a.purchasing_document, a.vendor, a.value_eur, a.first_clear_ts,
    b.case_id as matched_case_id, b.purchasing_document as matched_document,
    b.first_clear_ts as matched_clear_ts,
    abs(date_diff('day', a.first_clear_ts, b.first_clear_ts)) as days_apart
from pay a
join pay b
  on a.vendor = b.vendor
 and a.value_eur = b.value_eur
 and a.purchasing_document <> b.purchasing_document
 and (a.first_clear_ts, a.case_id) > (b.first_clear_ts, b.case_id)   -- each pair once
 and abs(date_diff('day', a.first_clear_ts, b.first_clear_ts)) <= 7
    );
    
  