-- Historial del segmento de cada entidad. valido_hasta es el último mes del tramo; es_actual marca
-- el tramo que llega al último corte disponible.
with historial as (
    select * from {{ ref('int_entidad_segmento_historial') }}
),

ultimo_corte as (
    select max(fecha_corte) as fecha_corte from {{ ref('int_entidad_mes') }}
)

select
    historial.ruc,
    historial.segmento,
    historial.valido_desde,
    historial.valido_hasta,
    historial.meses_reportados,
    historial.valido_hasta = ultimo_corte.fecha_corte as es_actual
from historial
cross join ultimo_corte
