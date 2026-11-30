select case_id from {{ ref('fct_item_controls') }} where value_eur < 0
union all
select case_id from {{ ref('fct_grir_snapshot') }} where age_days < 0 or value_eur < 0
