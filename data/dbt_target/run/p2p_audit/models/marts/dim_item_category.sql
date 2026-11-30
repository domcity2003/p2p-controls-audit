
    

    create  table
      "p2p"."main"."dim_item_category__dbt_tmp"
  
    
    as (
      -- The four item categories defined by the BPI 2019 dataset, with the intended flow of each.
select * from (values
  ('3-way match, invoice after GR',  true,  'PO -> goods receipt -> invoice receipt -> payment (GR-based invoice verification is ON)'),
  ('3-way match, invoice before GR', true,  'PO -> goods receipt and invoice receipt in either order -> payment'),
  ('2-way match',                    false, 'PO -> invoice receipt -> payment (no goods receipt expected)'),
  ('Consignment',                    true,  'PO -> goods receipt (vendor-held stock; no invoice expected in this log)')
) t(item_category, gr_required, intended_flow)
    );
    
  