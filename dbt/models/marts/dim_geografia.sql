-- Un registro por cantón, con el nombre más reciente de cantón y provincia.
select
    codigo_canton,
    left(codigo_canton, 2) as codigo_provincia,
    arg_max(canton, fecha_corte) as canton,
    arg_max(provincia, fecha_corte) as provincia
from {{ ref('stg_seps__volumen_credito') }}
group by codigo_canton
