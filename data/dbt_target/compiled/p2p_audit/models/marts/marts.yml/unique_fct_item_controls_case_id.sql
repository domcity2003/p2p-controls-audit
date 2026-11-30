
    
    

select
    case_id as unique_field,
    count(*) as n_records

from "p2p"."main"."fct_item_controls"
where case_id is not null
group by case_id
having count(*) > 1


