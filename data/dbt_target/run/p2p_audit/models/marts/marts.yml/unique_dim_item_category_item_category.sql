
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    

select
    item_category as unique_field,
    count(*) as n_records

from "p2p"."main"."dim_item_category"
where item_category is not null
group by item_category
having count(*) > 1



  
  
      
    ) dbt_internal_test