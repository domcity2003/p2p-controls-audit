
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select activity
from "p2p"."main"."stg_events"
where activity is null



  
  
      
    ) dbt_internal_test