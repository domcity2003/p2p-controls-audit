
  
  create view "p2p"."main"."stg_cases__dbt_tmp" as (
    -- One row per purchase-order item (the "case" in the XES log).
select
    case_id,
    "Purchasing Document"             as purchasing_document,
    "Item"                            as item,
    "Vendor"                          as vendor,
    "Name"                            as vendor_name,
    "Company"                         as company,
    "Document Type"                   as document_type,
    "Item Type"                       as item_type,
    "Item Category"                   as item_category,
    "Spend area text"                 as spend_area,
    "Sub spend area text"             as sub_spend_area,
    "Spend classification text"       as spend_classification,
    "Source"                          as source_system,
    ("GR-Based Inv. Verif." = 'true') as gr_based_inv_verif,
    ("Goods Receipt" = 'true')        as gr_expected
from "p2p"."main"."raw_cases"
  );
