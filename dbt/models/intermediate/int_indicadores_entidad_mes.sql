{% set rubros = [
    'activo', 'patrimonio', 'ingresos', 'gastos', 'cartera_bruta',
    'cartera_improductiva', 'fondos_disponibles', 'depositos_corto_plazo'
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

-- Activo promedio desde diciembre del año anterior hasta el mes de corte, y cuántos meses hay.
activo_promedio as (
    select
        corte.ruc,
        corte.fecha_corte,
        avg(historia.activo) as activo_promedio,
        count(*) as meses_con_activo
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
        rubros.activo as solvencia_denominador,
        rubros.fondos_disponibles as liquidez_numerador,
        rubros.depositos_corto_plazo as liquidez_denominador,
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
            when activo_promedio.meses_con_activo = rubros.mes + 1
                then activo_promedio.activo_promedio
        end as roa_denominador
    from rubros
    inner join activo_promedio
        on
            rubros.ruc = activo_promedio.ruc
            and rubros.fecha_corte = activo_promedio.fecha_corte
)

select
    *,
    {{ dividir('morosidad_numerador', 'morosidad_denominador') }} as morosidad,
    {{ dividir('solvencia_numerador', 'solvencia_denominador') }} as solvencia,
    {{ dividir('liquidez_numerador', 'liquidez_denominador') }} as liquidez,
    {{ dividir('roa_numerador', 'roa_denominador') }} as roa
from componentes
