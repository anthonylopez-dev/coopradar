-- Cada mes reportado por una entidad cae en exactamente un tramo del historial de segmento, y
-- con el mismo segmento.
select
    entidad_mes.ruc,
    entidad_mes.fecha_corte,
    count(historial.ruc) as tramos,
    count(*) filter (where historial.segmento = entidad_mes.segmento) as tramos_mismo_segmento
from {{ ref('int_entidad_mes') }} as entidad_mes
left join {{ ref('dim_entidad_segmento') }} as historial
    on
        entidad_mes.ruc = historial.ruc
        and entidad_mes.fecha_corte between historial.valido_desde and historial.valido_hasta
group by entidad_mes.ruc, entidad_mes.fecha_corte
having count(historial.ruc) != 1 or tramos_mismo_segmento != 1
