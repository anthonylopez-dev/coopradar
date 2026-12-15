-- Semáforo por entidad, mes e indicador según su percentil de riesgo dentro del grupo de pares:
-- el percentil se invierte en los indicadores donde un valor bajo es riesgoso. Deterioro: cambio
-- del indicador frente a 6 y 12 meses antes, con signo positivo cuando empeora.
with percentiles as (
    select * from {{ ref('int_percentiles_pares') }}
),

umbrales as (
    select * from {{ ref('umbrales_alertas') }}
),

con_riesgo as (
    select
        percentiles.ruc,
        percentiles.fecha_corte,
        percentiles.indicador,
        percentiles.grupo_pares,
        percentiles.valor,
        percentiles.percentil,
        percentiles.entidades_pares,
        umbrales.direccion_riesgo,
        umbrales.percentil_amarillo,
        umbrales.percentil_rojo,
        case umbrales.direccion_riesgo when 'alto' then 1 else -1 end as signo_riesgo,
        case umbrales.direccion_riesgo
            when 'alto' then percentiles.percentil else 1 - percentiles.percentil
        end as percentil_riesgo
    from percentiles
    inner join umbrales on percentiles.indicador = umbrales.indicador
)

select
    actual.ruc,
    actual.fecha_corte,
    actual.indicador,
    actual.grupo_pares,
    actual.valor,
    actual.percentil,
    actual.percentil_riesgo,
    actual.entidades_pares,
    actual.direccion_riesgo,
    case
        when actual.percentil_riesgo >= actual.percentil_rojo then 'rojo'
        when actual.percentil_riesgo >= actual.percentil_amarillo then 'amarillo'
        else 'verde'
    end as semaforo,
    (actual.valor - hace_6.valor) * actual.signo_riesgo as deterioro_6m,
    (actual.valor - hace_12.valor) * actual.signo_riesgo as deterioro_12m
from con_riesgo as actual
left join con_riesgo as hace_6
    on
        actual.ruc = hace_6.ruc
        and actual.indicador = hace_6.indicador
        and hace_6.fecha_corte = last_day(actual.fecha_corte - interval 6 month)
left join con_riesgo as hace_12
    on
        actual.ruc = hace_12.ruc
        and actual.indicador = hace_12.indicador
        and hace_12.fecha_corte = last_day(actual.fecha_corte - interval 12 month)
