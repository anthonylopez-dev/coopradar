-- Segmento y razón social de cada entidad en cada mes.
select distinct
    ruc,
    fecha_corte,
    segmento,
    razon_social
from {{ ref('stg_seps__estados_financieros') }}
