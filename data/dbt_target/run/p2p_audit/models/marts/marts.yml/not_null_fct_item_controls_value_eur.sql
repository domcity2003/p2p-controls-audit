
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select value_eur
from "p2p"."main"."fct_item_controls"
where value_eur is null



  
  
      
    ) dbt_internal_test