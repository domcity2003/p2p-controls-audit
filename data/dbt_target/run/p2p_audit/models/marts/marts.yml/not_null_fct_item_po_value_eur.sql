
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select po_value_eur
from "p2p"."main"."fct_item"
where po_value_eur is null



  
  
      
    ) dbt_internal_test