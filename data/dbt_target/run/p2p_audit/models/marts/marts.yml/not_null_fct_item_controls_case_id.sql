
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select case_id
from "p2p"."main"."fct_item_controls"
where case_id is null



  
  
      
    ) dbt_internal_test