-- Las carteras por tipo de crédito suman la cartera bruta (tolerancia de 1 USD), así que la
-- mezcla de cartera de cada entidad suma 1.
-- Excepción conocida (docs/fuentes.md): RUC 1891723241001 en febrero de 2015 reporta la cuenta 14
-- sin su desglose por tipo de crédito.
select
    ruc,
    fecha_corte,
    cartera_bruta,
    cartera_productivo + cartera_consumo + cartera_inmobiliario + cartera_microcredito
    + cartera_vivienda_interes_social_publico + cartera_educativo as suma_tipos
from {{ ref('int_indicadores_entidad_mes') }}
where
    abs(cartera_bruta - suma_tipos) > 1
    and not (ruc = '1891723241001' and fecha_corte = date '2015-02-28')
