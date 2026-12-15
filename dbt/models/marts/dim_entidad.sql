with entidad_mes as (
    select * from {{ ref('int_entidad_mes') }}
),

ultimo_corte as (
    select max(fecha_corte) as fecha_corte from entidad_mes
)

select
    entidad_mes.ruc,
    arg_max(entidad_mes.razon_social, entidad_mes.fecha_corte) as razon_social,
    arg_max(entidad_mes.segmento, entidad_mes.fecha_corte) as segmento_actual,
    min(entidad_mes.fecha_corte) as primer_mes,
    max(entidad_mes.fecha_corte) as ultimo_mes,
    max(entidad_mes.fecha_corte) = any_value(ultimo_corte.fecha_corte) as activa
from entidad_mes
cross join ultimo_corte
group by entidad_mes.ruc
