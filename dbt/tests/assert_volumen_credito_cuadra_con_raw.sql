-- La suma de operaciones y montos de staging (y del fct) debe ser igual a la de raw, sin los
-- segmentos 4 y 5: el tipado y la agregación no pierden ni duplican filas.
with crudo as (
    select
        sum(cast(nro_operaciones as bigint)) as operaciones,
        sum(cast(replace(nullif(trim(monto_concedido_usd), ''), ',', '.') as decimal(18, 2))) as monto
    from {{ source('raw', 'volumen_credito') }}
    where trim(segmento) not in ('SEGMENTO 4', 'SEGMENTO 5')
),

staging as (
    select
        sum(nro_operaciones) as operaciones,
        sum(monto_concedido) as monto
    from {{ ref('stg_seps__volumen_credito') }}
),

hechos as (
    select
        sum(nro_operaciones) as operaciones,
        sum(monto_concedido) as monto
    from {{ ref('fct_volumen_credito') }}
)

select *
from crudo, staging, hechos
where
    crudo.operaciones != staging.operaciones
    or crudo.operaciones != hechos.operaciones
    or crudo.monto != staging.monto
    or crudo.monto != hechos.monto
