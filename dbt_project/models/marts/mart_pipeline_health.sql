select
    'ieso_demand' as source_name,
    max(extract_date) as last_extract_date,
    max(loaded_at) as last_loaded_at,
    count(*) as raw_rows,
    count(distinct extract_date) as snapshots
from {{ source('raw', 'ieso_demand') }}

union all

select
    'open_meteo' as source_name,
    max(cast(extracted_at as date)) as last_extract_date,
    max(loaded_at) as last_loaded_at,
    count(*) as raw_rows,
    count(distinct source_file) as snapshots
from {{ source('raw', 'open_meteo') }}