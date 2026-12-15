{#
  Razón de sumas para segmento y sistema: suma de numeradores sobre suma de denominadores,
  solo con las entidades que tienen denominador. Se usa dentro de un select agrupado.
#}
{% macro agregar_indicadores() -%}
    {%- for indicador in ['morosidad', 'solvencia', 'liquidez', 'roa'] %}
    sum({{ indicador }}_numerador) filter (where {{ indicador }}_denominador is not null)
        as {{ indicador }}_numerador,
    sum({{ indicador }}_denominador) as {{ indicador }}_denominador,
    {{ dividir(
        'sum(' ~ indicador ~ '_numerador) filter (where ' ~ indicador ~ '_denominador is not null)',
        'sum(' ~ indicador ~ '_denominador)'
    ) }} as {{ indicador }},
    {%- endfor %}
    count(*) as entidades
{%- endmacro %}
