
    
    

with child as (
    select case_id as from_field
    from "p2p"."main"."stg_events"
    where case_id is not null
),

parent as (
    select case_id as to_field
    from "p2p"."main"."stg_cases"
)

select
    from_field

from child
left join parent
    on child.from_field = parent.to_field

where parent.to_field is null


