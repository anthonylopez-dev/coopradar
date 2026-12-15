{# Indicadores de fct_indicadores_mensuales. Cada uno tiene columnas <nombre>, <nombre>_numerador y
   <nombre>_denominador; los agregados los suman con razón de sumas. #}
{% macro indicadores() -%}
    {{ return([
        'morosidad', 'cobertura', 'solvencia', 'liquidez', 'roa', 'roe', 'eficiencia',
        'intermediacion', 'crecimiento_activo', 'crecimiento_cartera', 'crecimiento_depositos',
        'mezcla_productivo', 'mezcla_consumo', 'mezcla_inmobiliario', 'mezcla_microcredito',
        'mezcla_vivienda_interes_social_publico', 'mezcla_educativo'
    ]) }}
{%- endmacro %}
