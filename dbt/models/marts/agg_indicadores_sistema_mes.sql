select
    fecha_corte,
    {{ agregar_indicadores() }}
from {{ ref('fct_indicadores_mensuales') }}
group by fecha_corte
