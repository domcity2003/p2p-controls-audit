select case_id from "p2p"."main"."fct_item_controls" where value_eur < 0
union all
select case_id from "p2p"."main"."fct_grir_snapshot" where age_days < 0 or value_eur < 0