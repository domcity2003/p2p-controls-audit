
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select vendor
from "p2p"."main"."stg_cases"
where vendor is null



  
  
      
    ) dbt_internal_test