
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

with all_values as (

    select
        item_category as value_field,
        count(*) as n_records

    from "p2p"."main"."stg_cases"
    group by item_category

)

select *
from all_values
where value_field not in (
    '3-way match, invoice after GR','3-way match, invoice before GR','2-way match','Consignment'
)



  
  
      
    ) dbt_internal_test