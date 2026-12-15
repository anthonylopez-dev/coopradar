{% set rubros = [
    'activo', 'patrimonio', 'ingresos', 'gastos', 'cartera_bruta', 'cartera_improductiva',
    'provisiones_cartera', 'fondos_disponibles', 'depositos_corto_plazo', 'depositos_vista_plazo',
    'obligaciones_publico', 'gastos_operacion', 'margen_financiero_neto',
    'cartera_productivo', 'cartera_consumo', 'cartera_inmobiliario', 'cartera_microcredito',
    'cartera_vivienda_interes_social_publico', 'cartera_educativo'
] %}
{% set categorias = [
    'productivo', 'consumo', 'inmobiliario', 'microcredito',
    'vivienda_interes_social_publico', 'educativo'
] %}

with rubros as (
    select
        ruc,
        fecha_corte,
        {%- for rubro in rubros %}
            sum(case when rubro = '{{ rubro }}' then saldo end) as {{ rubro }},
        {%- endfor %}
        month(fecha_corte) as mes
    from {{ ref('int_saldos_por_rubro') }}
    group by ruc, fecha_corte
),

-- Activo y patrimonio promedio desde diciembre del año anterior hasta el mes de corte, y
-- cuántos meses hay.
promedios as (
    select
        corte.ruc,
        corte.fecha_corte,
        avg(historia.activo) as activo_promedio,
        avg(historia.patrimonio) as patrimonio_promedio,
        count(*) as meses_promedio
    from rubros as corte
    inner join rubros as historia
        on
            corte.ruc = historia.ruc
            and historia.fecha_corte
            between make_date(year(corte.fecha_corte) - 1, 12, 31) and corte.fecha_corte
    group by corte.ruc, corte.fecha_corte
),

componentes as (
    select
        rubros.*,
        rubros.cartera_improductiva as morosidad_numerador,
        rubros.cartera_bruta as morosidad_denominador,
        rubros.provisiones_cartera as cobertura_numerador,
        rubros.cartera_improductiva as cobertura_denominador,
        rubros.activo as solvencia_denominador,
        rubros.fondos_disponibles as liquidez_numerador,
        rubros.depositos_corto_plazo as liquidez_denominador,
        rubros.gastos_operacion as eficiencia_numerador,
        rubros.margen_financiero_neto as eficiencia_denominador,
        rubros.cartera_bruta as intermediacion_numerador,
        rubros.depositos_vista_plazo as intermediacion_denominador,
        anterior.activo as crecimiento_activo_denominador,
        anterior.cartera_bruta as crecimiento_cartera_denominador,
        anterior.obligaciones_publico as crecimiento_depositos_denominador,
        {%- for categoria in categorias %}
            rubros.cartera_{{ categoria }} as mezcla_{{ categoria }}_numerador,
            rubros.cartera_bruta as mezcla_{{ categoria }}_denominador,
        {%- endfor %}
        rubros.ingresos - rubros.gastos as resultado_acumulado,
        -- Enero a noviembre: el resultado del año aún no está en el patrimonio (cuenta 3).
        rubros.patrimonio
        + case when rubros.mes < 12 then rubros.ingresos - rubros.gastos else 0 end
            as solvencia_numerador,
        (rubros.ingresos - rubros.gastos) * 12 / rubros.mes as roa_numerador,
        -- Como la ficha de la SEPS: activo de diciembre en diciembre; en los demás meses,
        -- activo promedio solo si están todos los meses desde diciembre anterior.
        case
            when rubros.mes = 12 then rubros.activo
            when promedios.meses_promedio = rubros.mes + 1 then promedios.activo_promedio
        end as roa_denominador,
        (rubros.ingresos - rubros.gastos) * 12 / rubros.mes as roe_numerador,
        -- Como la ficha de la SEPS: en diciembre, patrimonio sin el resultado del año; en los
        -- demás meses, patrimonio promedio con todos los meses desde diciembre anterior.
        case
            when rubros.mes = 12 then rubros.patrimonio - (rubros.ingresos - rubros.gastos)
            when promedios.meses_promedio = rubros.mes + 1 then promedios.patrimonio_promedio
        end as roe_denominador,
        -- Crecimiento interanual como (actual - año anterior) / año anterior, para que la
        -- razón de sumas de segmento y sistema sea el crecimiento del agregado.
        rubros.activo - anterior.activo as crecimiento_activo_numerador,
        rubros.cartera_bruta - anterior.cartera_bruta as crecimiento_cartera_numerador,
        rubros.obligaciones_publico - anterior.obligaciones_publico
            as crecimiento_depositos_numerador
    from rubros
    inner join promedios
        on
            rubros.ruc = promedios.ruc
            and rubros.fecha_corte = promedios.fecha_corte
    left join rubros as anterior
        on
            rubros.ruc = anterior.ruc
            and anterior.fecha_corte = last_day(rubros.fecha_corte - interval 12 month)
)

select
    *,
    {%- for indicador in indicadores() %}
        {{ dividir(indicador ~ '_numerador', indicador ~ '_denominador') }} as {{ indicador }}
        {%- if not loop.last %},{% endif %}
    {%- endfor %}
from componentes
