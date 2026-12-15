-- Tabla y no vista: agrega unos 10 millones de filas y la consultan varios modelos y tests.
{{ config(materialized='table') }}

-- Grano: mes × segmento × columnas descriptivas. La base no publica la entidad y repite
-- combinaciones de columnas, así que se suman sujetos, operaciones y monto.
-- Se excluyen los segmentos 4 y 5 (fuera del alcance; aparecen en 2023 y 2024).
with origen as (
    -- Columnas en el orden de la fuente, para revisarlas contra docs/fuentes.md.
    select  -- noqa: ST06
        cast(nro_sujetos_credito as bigint) as nro_sujetos_credito,
        cast(nro_operaciones as bigint) as nro_operaciones,
        nullif(trim(tipo_operacion), '') as tipo_operacion,
        nullif(trim(estado_operacion), '') as estado_operacion,
        nullif(trim(segmento), '') as segmento,
        nullif(trim(codigo_actividad_economica), '') as codigo_actividad_economica,
        nullif(trim(actividad_economica_seccion), '') as actividad_economica_seccion,
        nullif(trim(actividad_economica_division), '') as actividad_economica_division,
        nullif(trim(actividad_economica_grupo), '') as actividad_economica_grupo,
        nullif(trim(actividad_economica_clase), '') as actividad_economica_clase,
        nullif(trim(actividad_economica_subclase), '') as actividad_economica_subclase,
        nullif(trim(actividad_economica), '') as actividad_economica,
        nullif(trim(provincia), '') as provincia,
        nullif(trim(canton), '') as canton,
        nullif(trim(parroquia), '') as parroquia,
        nullif(trim(codigo_dpa), '') as codigo_dpa,
        nullif(trim(tipo_credito_general), '') as tipo_credito_general,
        nullif(trim(tipo_de_credito), '') as tipo_credito,
        nullif(trim(destino_financiero), '') as destino_financiero,
        nullif(trim(instruccion), '') as instruccion,
        nullif(trim(sexo), '') as sexo,
        nullif(trim(rango_edad), '') as rango_edad,
        nullif(trim(rango_monto_credito_concedido), '') as rango_monto,
        nullif(trim(rango_plazo_original_concesion), '') as rango_plazo,
        nullif(trim(tipo_persona), '') as tipo_persona,
        -- dd/mm/aaaa hasta 2024; desde 2025, 'aaaa-mm-dd 00:00:00,000'.
        case
            when trim(fecha_de_corte) like '__/__/____'
                then cast(strptime(trim(fecha_de_corte), '%d/%m/%Y') as date)
            else cast(strptime(left(trim(fecha_de_corte), 10), '%Y-%m-%d') as date)
        end as fecha_corte,
        -- Decimal con punto hasta 2020 y con coma desde 2021; 2015 trae montos en blanco.
        cast(replace(nullif(trim(monto_concedido_usd), ''), ',', '.') as decimal(18, 2))
            as monto_concedido
    from {{ source('raw', 'volumen_credito') }}
    where trim(segmento) not in ('SEGMENTO 4', 'SEGMENTO 5')
)

select
    fecha_corte,
    segmento,
    tipo_operacion,
    estado_operacion,
    tipo_credito_general,
    tipo_credito,
    provincia,
    canton,
    parroquia,
    codigo_actividad_economica,
    actividad_economica_seccion,
    actividad_economica_division,
    actividad_economica_grupo,
    actividad_economica_clase,
    actividad_economica_subclase,
    actividad_economica,
    destino_financiero,
    instruccion,
    sexo,
    rango_edad,
    rango_monto,
    rango_plazo,
    tipo_persona,
    -- El DPA trae el cantón (4 dígitos, a veces sin el cero inicial) hasta 2020 y la
    -- parroquia (6 dígitos) desde 2021. '-99' (2015 y 2016) es "NO DEFINIDO" y pasa a '0000'.
    case
        when codigo_dpa = '-99' then '0000'
        when length(codigo_dpa) = 6 then left(codigo_dpa, 4)
        else lpad(codigo_dpa, 4, '0')
    end as codigo_canton,
    case when length(codigo_dpa) = 6 then codigo_dpa end as codigo_parroquia,
    sum(nro_sujetos_credito) as nro_sujetos_credito,
    sum(nro_operaciones) as nro_operaciones,
    sum(monto_concedido) as monto_concedido
from origen
group by all
