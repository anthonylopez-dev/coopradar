-- Identidad contable por entidad y mes, con tolerancia de 1 USD:
-- enero a noviembre 1 + 4 = 2 + 3 + 5; diciembre 1 = 2 + 3 (resultado ya cerrado en el patrimonio).
-- Excepción conocida (docs/fuentes.md): RUC 1891723241001 en febrero de 2015, con patrimonio
-- negativo, reporta la forma de diciembre.
with elementos as (
    select
        ruc,
        fecha_corte,
        sum(case when codigo_cuenta = '1' then saldo else 0 end) as activo,
        sum(case when codigo_cuenta = '2' then saldo else 0 end) as pasivo,
        sum(case when codigo_cuenta = '3' then saldo else 0 end) as patrimonio,
        sum(case when codigo_cuenta = '4' then saldo else 0 end) as gastos,
        sum(case when codigo_cuenta = '5' then saldo else 0 end) as ingresos
    from {{ ref('stg_seps__estados_financieros') }}
    where codigo_cuenta in ('1', '2', '3', '4', '5')
    group by ruc, fecha_corte
)

select
    *,
    case
        when month(fecha_corte) = 12 then activo - (pasivo + patrimonio)
        else (activo + gastos) - (pasivo + patrimonio + ingresos)
    end as diferencia
from elementos
where
    abs(diferencia) > 1
    and not (ruc = '1891723241001' and fecha_corte = date '2015-02-28')
