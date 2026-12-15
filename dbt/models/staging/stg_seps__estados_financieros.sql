with origen as (
    select * from {{ source('raw', 'estados_financieros') }}
)

select
    ruc,
    razon_social,
    segmento,
    cuenta as codigo_cuenta,
    descripcion_cuenta,
    _archivo as archivo_origen,
    cast(strptime(fecha_de_corte, '%Y-%m-%d') as date) as fecha_corte,
    -- Decimal con punto hasta 2022 y con coma desde 2023; no hay separador de miles.
    cast(replace(saldo_usd, ',', '.') as decimal(18, 2)) as saldo
from origen
