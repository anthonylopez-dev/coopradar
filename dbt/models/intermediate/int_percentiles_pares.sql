-- Percentil de cada indicador de cada entidad dentro de su grupo de pares y mes (0 = menor valor,
-- 1 = mayor). La dirección del riesgo se aplica en las alertas. Las entidades sin el indicador
-- no entran al cálculo.
with indicadores as (
    unpivot (
        select
            ruc,
            fecha_corte,
            {{ indicadores() | join(', ') }}
        from {{ ref('int_indicadores_entidad_mes') }}
    )
    on {{ indicadores() | join(', ') }}
    into name indicador value valor
),

con_pares as (
    select
        indicadores.ruc,
        indicadores.fecha_corte,
        indicadores.indicador,
        indicadores.valor,
        segmentos.grupo_pares
    from indicadores
    inner join {{ ref('int_entidad_mes') }} as entidad_mes
        on
            indicadores.ruc = entidad_mes.ruc
            and indicadores.fecha_corte = entidad_mes.fecha_corte
    inner join {{ ref('dim_segmento') }} as segmentos
        on entidad_mes.segmento = segmentos.segmento
)

select
    ruc,
    fecha_corte,
    indicador,
    grupo_pares,
    valor,
    percent_rank() over (
        partition by grupo_pares, fecha_corte, indicador order by valor
    ) as percentil,
    count(*) over (partition by grupo_pares, fecha_corte, indicador) as entidades_pares
from con_pares
