
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select item_category
from "p2p"."main"."dim_item_category"
where item_category is null



  
  
      
    ) dbt_internal_test