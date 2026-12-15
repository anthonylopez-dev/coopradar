{# División para indicadores: NULL si el denominador es nulo, cero o negativo. #}
{% macro dividir(numerador, denominador) -%}
    case when {{ denominador }} > 0 then {{ numerador }} / {{ denominador }} end
{%- endmacro %}
