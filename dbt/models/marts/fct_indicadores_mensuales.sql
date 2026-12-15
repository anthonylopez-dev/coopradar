select
    indicadores.ruc,
    indicadores.fecha_corte,
    entidad_mes.segmento,
    indicadores.morosidad,
    indicadores.solvencia,
    indicadores.liquidez,
    indicadores.roa,
    indicadores.morosidad_numerador,
    indicadores.morosidad_denominador,
    indicadores.solvencia_numerador,
    indicadores.solvencia_denominador,
    indicadores.liquidez_numerador,
    indicadores.liquidez_denominador,
    indicadores.roa_numerador,
    indicadores.roa_denominador
from {{ ref('int_indicadores_entidad_mes') }} as indicadores
inner join {{ ref('int_entidad_mes') }} as entidad_mes
    on
        indicadores.ruc = entidad_mes.ruc
        and indicadores.fecha_corte = entidad_mes.fecha_corte
