-- Segmento de cada entidad en rangos continuos: una fila por cada tramo en que la entidad
-- reportó en el mismo segmento (historial tipo SCD 2 derivado de los datos).
with entidad_mes as (
    select
        ruc,
        fecha_corte,
        segmento,
        lag(segmento) over (partition by ruc order by fecha_corte) as segmento_anterior
    from {{ ref('int_entidad_mes') }}
),

tramos as (
    select
        ruc,
        fecha_corte,
        segmento,
        sum(case when segmento_anterior is distinct from segmento then 1 else 0 end)
            over (partition by ruc order by fecha_corte) as tramo
    from entidad_mes
)

select
    ruc,
    segmento,
    tramo,
    min(fecha_corte) as valido_desde,
    max(fecha_corte) as valido_hasta,
    count(*) as meses_reportados
from tramos
group by ruc, segmento, tramo
