select
    codigo_cuenta,
    arg_max(descripcion_cuenta, fecha_corte) as descripcion,
    case length(codigo_cuenta)
        when 1 then 'elemento'
        when 2 then 'grupo'
        when 4 then 'cuenta'
        when 6 then 'subcuenta'
    end as nivel,
    min(fecha_corte) as primer_mes,
    max(fecha_corte) as ultimo_mes
from {{ ref('stg_seps__estados_financieros') }}
group by codigo_cuenta
