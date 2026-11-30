select case_id from {{ ref('stg_events') }}
where activity = 'Create Purchase Order Item'
group by case_id having count(*) <> 1
union all
select case_id from {{ ref('stg_cases') }}
where case_id not in (select case_id from {{ ref('stg_events') }} where activity = 'Create Purchase Order Item')
