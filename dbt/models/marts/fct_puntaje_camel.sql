-- Puntaje analítico tipo CAMEL por entidad y mes, NO una calificación oficial. Cada indicador se
-- puntúa de 1 (mejor) a 5 (peor) por quintil de su percentil de riesgo dentro del grupo de pares:
-- C solvencia, A promedio de morosidad y cobertura, M eficiencia, E ROA, L liquidez. El compuesto
-- es el promedio ponderado con var('pesos_camel'); NULL si falta algún componente.
{% set pesos = var('pesos_camel') %}

with puntos as (
    select
        ruc,
        fecha_corte,
        indicador,
        semaforo,
        least(5, 1 + floor(percentil_riesgo * 5)) as puntos
    from {{ ref('fct_alertas_riesgo') }}
),

componentes as (
    select
        ruc,
        fecha_corte,
        max(puntos) filter (where indicador = 'solvencia') as componente_c,
        avg(puntos) filter (where indicador in ('morosidad', 'cobertura'))
            as componente_a_parcial,
        count(*) filter (where indicador in ('morosidad', 'cobertura')) as indicadores_a,
        max(puntos) filter (where indicador = 'eficiencia') as componente_m,
        max(puntos) filter (where indicador = 'roa') as componente_e,
        max(puntos) filter (where indicador = 'liquidez') as componente_l,
        count(*) filter (where semaforo = 'rojo') as indicadores_en_rojo,
        count(*) filter (where semaforo = 'amarillo') as indicadores_en_amarillo
    from puntos
    group by ruc, fecha_corte
),

con_a as (
    select
        *,
        case when indicadores_a = 2 then componente_a_parcial end as componente_a
    from componentes
)

select
    con_a.ruc,
    con_a.fecha_corte,
    entidad_mes.segmento,
    con_a.componente_c,
    con_a.componente_a,
    con_a.componente_m,
    con_a.componente_e,
    con_a.componente_l,
    (
        {{ pesos.c }} * con_a.componente_c
        + {{ pesos.a }} * con_a.componente_a
        + {{ pesos.m }} * con_a.componente_m
        + {{ pesos.e }} * con_a.componente_e
        + {{ pesos.l }} * con_a.componente_l
    ) / {{ pesos.c + pesos.a + pesos.m + pesos.e + pesos.l }} as puntaje_compuesto,
    con_a.indicadores_en_rojo,
    con_a.indicadores_en_amarillo
from con_a
inner join {{ ref('int_entidad_mes') }} as entidad_mes
    on
        con_a.ruc = entidad_mes.ruc
        and con_a.fecha_corte = entidad_mes.fecha_corte
