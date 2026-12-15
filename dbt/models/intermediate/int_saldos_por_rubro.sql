with saldos as (
    select
        ruc,
        fecha_corte,
        codigo_cuenta,
        saldo
    from {{ ref('stg_seps__estados_financieros') }}
),

mapeo as (
    select * from {{ ref('mapeo_cuentas') }}
)

select
    saldos.ruc,
    saldos.fecha_corte,
    mapeo.rubro,
    sum(coalesce(saldos.saldo, 0) * mapeo.signo) as saldo
from saldos
inner join mapeo
    on
        saldos.codigo_cuenta = mapeo.codigo_cuenta
        and saldos.fecha_corte >= mapeo.vigente_desde
        and (mapeo.vigente_hasta is null or saldos.fecha_corte <= mapeo.vigente_hasta)
group by saldos.ruc, saldos.fecha_corte, mapeo.rubro
