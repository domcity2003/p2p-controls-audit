
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  -- BPI 2019 publishes 251,734 items and 1,595,923 events. Returns a row if we lost any.
select 'items' as what, count(*) as n from "p2p"."main"."stg_cases" having count(*) <> 251734
union all
select 'events', count(*) from "p2p"."main"."stg_events" having count(*) <> 1595923
  
  
      
    ) dbt_internal_test