{# Usa el nombre de esquema configurado (staging, intermediate, marts) sin el prefijo del target. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name | trim if custom_schema_name is not none else target.schema }}
{%- endmacro %}
