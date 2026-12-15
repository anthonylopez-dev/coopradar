-- Un registro por mes de corte del periodo cubierto por las dos bases, con el evento que lo cubre.
with limites as (
    select
        min(fecha_corte) as desde,
        max(fecha_corte) as hasta
    from {{ ref('int_entidad_mes') }}
),

meses as (
    select cast(last_day(serie.mes) as date) as fecha_corte
    from limites
    cross join
        generate_series(date_trunc('month', limites.desde), limites.hasta, interval 1 month)
            as serie (mes)
),

eventos as (
    select * from {{ ref('eventos') }}
)

select
    meses.fecha_corte,
    eventos.evento,
    year(meses.fecha_corte) as anio,
    month(meses.fecha_corte) as mes,
    quarter(meses.fecha_corte) as trimestre,
    case month(meses.fecha_corte)
        when 1 then 'enero'
        when 2 then 'febrero'
        when 3 then 'marzo'
        when 4 then 'abril'
        when 5 then 'mayo'
        when 6 then 'junio'
        when 7 then 'julio'
        when 8 then 'agosto'
        when 9 then 'septiembre'
        when 10 then 'octubre'
        when 11 then 'noviembre'
        when 12 then 'diciembre'
    end as nombre_mes,
    month(meses.fecha_corte) = 12 as es_cierre_anio
from meses
left join eventos
    on meses.fecha_corte between eventos.fecha_inicio and last_day(eventos.fecha_fin)
