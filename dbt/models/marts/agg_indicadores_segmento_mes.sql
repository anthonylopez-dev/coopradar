select
    fecha_corte,
    segmento,
    {{ agregar_indicadores() }}
from {{ ref('fct_indicadores_mensuales') }}
group by fecha_corte, segmento
