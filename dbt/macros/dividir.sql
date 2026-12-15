{# División para indicadores: NULL si el denominador es nulo, cero o negativo. Los argumentos van
   entre paréntesis para que una expresión compuesta conserve su precedencia. #}
{% macro dividir(numerador, denominador) -%}
    case when ({{ denominador }}) > 0 then ({{ numerador }}) / ({{ denominador }}) end
{%- endmacro %}
