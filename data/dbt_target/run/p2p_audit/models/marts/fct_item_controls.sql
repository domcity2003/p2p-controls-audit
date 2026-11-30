
    

    create  table
      "p2p"."main"."fct_item_controls__dbt_tmp"
  
    
    as (
      -- One row per PO item, one boolean per control test, plus the exposure (EUR).
-- Exposure = the item's net value. The log carries no separate invoice amount (see README limits).
select
    case_id, vendor, vendor_name, company, item_category, spend_area,
    coalesce(po_value_eur, final_value_eur) as value_eur,
    (n_clear > 0)                           as has_payment,

    -- C1: payment of an item that needs a goods receipt, with no net goods receipt on file
    (item_category in ('3-way match, invoice after GR', '3-way match, invoice before GR')
        and n_clear > 0 and net_gr_count <= 0)                                   as c01_cleared_without_gr,

    -- C1b: in the GR-based category the invoice must follow the goods receipt
    (item_category = '3-way match, invoice after GR'
        and first_ir_seq is not null
        and (first_gr_seq is null or first_ir_seq < first_gr_seq))               as c01b_invoice_before_gr_in_gr_based,

    -- C2: item value differs when the first invoice is booked vs when the PO was created
    (value_at_first_ir_eur is not null and po_value_eur is not null
        and value_at_first_ir_eur <> po_value_eur)                               as c02_value_differs_at_invoice,

    -- C2b: item value changed at any point after PO creation
    (max_value_eur <> min_value_eur)                                             as c02b_value_changed_any_time,

    -- C3: vendor invoice dated more than one day before the PO was created (after-the-fact PO)
    (first_vendor_invoice_ts is not null and po_create_ts is not null
        and first_vendor_invoice_ts < po_create_ts - interval 1 day)             as c03_after_the_fact_po,

    -- C3b: invoice booked in the system before the PO exists
    (first_ir_seq is not null and po_create_seq is not null
        and first_ir_seq < po_create_seq)                                        as c03b_invoice_booked_before_po,

    -- C4: price or quantity changed after goods or invoice receipt was already booked
    (n_price_chg_after_commit > 0)                                               as c04a_price_change_after_receipt,
    (n_qty_chg_after_commit > 0)                                                 as c04b_qty_change_after_receipt,

    -- C5: segregation of duties (human users only)
    (len(list_intersect(po_users, ir_users)) > 0)                                as c05a_same_user_po_and_invoice,
    (len(list_intersect(gr_users, ir_users)) > 0)                                as c05b_same_user_gr_and_invoice,
    (len(list_intersect(po_users, gr_users)) > 0)                                as c05c_same_user_po_and_gr,
    -- C5d: the person who booked the invoice also cleared (paid) it
    (len(list_intersect(ir_users, clear_users)) > 0)                             as c05d_same_user_invoice_and_payment
    ,
    -- Applicable population for each test (the denominator of its exception rate)
    (item_category in ('3-way match, invoice after GR', '3-way match, invoice before GR') and n_clear > 0) as app_c01,
    (item_category = '3-way match, invoice after GR' and n_ir > 0) as app_c01b,
    (n_ir > 0)                                                                   as app_c02,
    (first_vendor_invoice_ts is not null)                                        as app_c03,
    (n_ir > 0)                                                                   as app_c03b,
    (n_gr > 0 or n_ir > 0)                                                       as app_c04,
    (len(po_users) > 0 and len(ir_users) > 0)                                    as app_c05a,
    (len(gr_users) > 0 and len(ir_users) > 0)                                    as app_c05b,
    (len(po_users) > 0 and len(gr_users) > 0)                                    as app_c05c,
    (len(ir_users) > 0 and len(clear_users) > 0)                                 as app_c05d
from "p2p"."main"."fct_item"
    );
    
  