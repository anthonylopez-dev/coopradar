select
    indicadores.ruc,
    indicadores.fecha_corte,
    entidad_mes.segmento,
    {%- for indicador in indicadores() %}
        indicadores.{{ indicador }},
    {%- endfor %}
    {%- for indicador in indicadores() %}
        indicadores.{{ indicador }}_numerador,
        indicadores.{{ indicador }}_denominador
        {%- if not loop.last %},{% endif %}
    {%- endfor %}
from {{ ref('int_indicadores_entidad_mes') }} as indicadores
inner join {{ ref('int_entidad_mes') }} as entidad_mes
    on
        indicadores.ruc = entidad_mes.ruc
        and indicadores.fecha_corte = entidad_mes.fecha_corte
