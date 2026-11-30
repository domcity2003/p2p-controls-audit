
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select po_create_ts
from "p2p"."main"."fct_item"
where po_create_ts is null



  
  
      
    ) dbt_internal_test