
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select net_worth_eur
from "p2p"."main"."stg_events"
where net_worth_eur is null



  
  
      
    ) dbt_internal_test