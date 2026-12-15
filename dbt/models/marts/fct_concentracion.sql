-- Concentración por mes, para cada segmento y para el sistema: índice de Herfindahl-Hirschman
-- (suma de participaciones en porcentaje al cuadrado, de 0 a 10 000) y participación de las 5 y
-- 10 entidades mayores, sobre activo y sobre cartera bruta.
with entidades as (
    select
        indicadores.fecha_corte,
        entidad_mes.segmento,
        indicadores.activo,
        indicadores.cartera_bruta
    from {{ ref('int_indicadores_entidad_mes') }} as indicadores
    inner join {{ ref('int_entidad_mes') }} as entidad_mes
        on
            indicadores.ruc = entidad_mes.ruc
            and indicadores.fecha_corte = entidad_mes.fecha_corte
),

por_ambito as (
    select
        fecha_corte,
        segmento as ambito,
        activo,
        cartera_bruta
    from entidades
    union all
    select
        fecha_corte,
        'SISTEMA' as ambito,
        activo,
        cartera_bruta
    from entidades
),

puestos as (
    select
        fecha_corte,
        ambito,
        activo,
        cartera_bruta,
        activo / sum(activo) over (partition by fecha_corte, ambito) as participacion_activo,
        cartera_bruta / nullif(sum(cartera_bruta) over (partition by fecha_corte, ambito), 0)
            as participacion_cartera,
        row_number() over (partition by fecha_corte, ambito order by activo desc) as puesto_activo,
        row_number() over (partition by fecha_corte, ambito order by cartera_bruta desc)
            as puesto_cartera
    from por_ambito
)

-- La participación de las mayores se calcula como suma de saldos sobre el total, no como suma de
-- participaciones, para que no pase de 1 por error de punto flotante.
select
    fecha_corte,
    ambito,
    count(*) as entidades,
    sum(power(participacion_activo * 100, 2)) as hhi_activo,
    sum(activo) filter (where puesto_activo <= 5) / sum(activo) as participacion_top5_activo,
    sum(activo) filter (where puesto_activo <= 10) / sum(activo) as participacion_top10_activo,
    sum(power(participacion_cartera * 100, 2)) as hhi_cartera,
    sum(cartera_bruta) filter (where puesto_cartera <= 5) / nullif(sum(cartera_bruta), 0)
        as participacion_top5_cartera,
    sum(cartera_bruta) filter (where puesto_cartera <= 10) / nullif(sum(cartera_bruta), 0)
        as participacion_top10_cartera
from puestos
group by fecha_corte, ambito
