-- Indicadores por segmento frente a los boletines de la SEPS, con la tolerancia de
-- var('tolerancia_validacion'). Falla si falta un valor propio o si la diferencia la supera,
-- salvo en las filas con una excepción documentada.
with propios as (
    unpivot (
        select
            fecha_corte,
            segmento,
            morosidad,
            cobertura,
            liquidez,
            roa,
            roe,
            eficiencia,
            intermediacion
        from {{ ref('agg_indicadores_segmento_mes') }}
    )
    on morosidad, cobertura, liquidez, roa, roe, eficiencia, intermediacion
    into name indicador value valor_propio
),

boletines as (
    select * from {{ ref('validacion_boletines') }}
)

select
    boletines.fecha_corte,
    boletines.segmento,
    boletines.indicador,
    boletines.valor_boletin,
    propios.valor_propio,
    propios.valor_propio - boletines.valor_boletin as diferencia
from boletines
left join propios
    on
        boletines.fecha_corte = propios.fecha_corte
        and boletines.segmento = propios.segmento
        and boletines.indicador = propios.indicador
where
    boletines.excepcion is null
    and (
        propios.valor_propio is null
        or abs(propios.valor_propio - boletines.valor_boletin) > {{ var('tolerancia_validacion') }}
    )
