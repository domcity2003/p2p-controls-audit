
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  select case_id from "p2p"."main"."stg_events"
where activity = 'Create Purchase Order Item'
group by case_id having count(*) <> 1
union all
select case_id from "p2p"."main"."stg_cases"
where case_id not in (select case_id from "p2p"."main"."stg_events" where activity = 'Create Purchase Order Item')
  
  
      
    ) dbt_internal_test