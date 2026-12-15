-- Saldo de cada cuenta por entidad y mes (unos 33 millones de filas). Se reconstruye completo en
-- cada ejecución, igual que la base.
select
    ruc,
    fecha_corte,
    codigo_cuenta,
    saldo
from {{ ref('stg_seps__estados_financieros') }}
