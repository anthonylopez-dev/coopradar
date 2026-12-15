-- Crédito concedido por mes, segmento, tipo de operación, tipo de crédito y cantón.
-- nro_sujetos_credito se suma entre filas y puede contar dos veces a quien recibió créditos
-- en más de una entidad, cantón o tipo.
select
    fecha_corte,
    segmento,
    tipo_operacion,
    estado_operacion,
    tipo_credito,
    codigo_canton,
    sum(nro_sujetos_credito) as nro_sujetos_credito,
    sum(nro_operaciones) as nro_operaciones,
    sum(monto_concedido) as monto_concedido
from {{ ref('stg_seps__volumen_credito') }}
group by all
