# Fuentes de datos: estructura real

Exploración hecha el 15 de diciembre de 2026 sobre el portal estadístico de la SEPS. Las cifras de estados financieros salen del histórico completo cargado en la fase 3; las de volumen de crédito, de la muestra de 2026 en `data/muestras/` (no versionada).

## Portal y descarga

- Página: https://estadisticas.seps.gob.ec/index.php/estadisticas-sfps/
- `robots.txt` solo bloquea `/wp-admin/` (permite `/wp-admin/admin-ajax.php`). La página de estadísticas y las descargas están permitidas.
- Cada archivo se enlaza como `https://estadisticas.seps.gob.ec/?sdm_process_download=1&download_id=<id>`. Algunos enlaces de la página usan `smd_process_download` en lugar de `sdm_process_download`; con `sdm` responden todos los identificadores probados.
- El enlace responde con un 302 hacia `/wp-content/uploads/<año>/<mes>/<nombre>.zip`. La ruta final cambia cuando la SEPS vuelve a subir el archivo; el `download_id` del año se mantiene.
- La respuesta final trae `Last-Modified`, `ETag` y `Content-Length`, y acepta peticiones `Range`. Con una petición de rango sobre el final del zip se puede leer su contenido sin descargarlo entero.
- Se descargó con el `User-Agent` `coopradar/0.1 (proyecto academico de analisis de datos)` y 2 segundos de pausa entre peticiones, sin bloqueos.
- Desde los servidores de GitHub Actions (runner de Ubuntu, diciembre de 2026) `estadisticas.seps.gob.ec` y `data.seps.gob.ec` (IP 190.152.152.51) agotan el tiempo de conexión por los puertos 443 y 80, igual que `www.gob.ec`; `www.seps.gob.ec`, alojado en Azure, sí responde. El portal estadístico no acepta conexiones desde fuera del país o desde centros de datos, así que el pipeline corre en un equipo en Ecuador.

## Organización de los archivos

Las dos bases se publican en un zip por año que acumula los meses de ese año, no en un archivo por mes. El zip del año en curso se reemplaza cada mes. El del año anterior también puede cambiar: el de estados financieros de 2025 se volvió a subir el 18 de febrero de 2026 y el de volumen de crédito de 2025, el 4 de mayo de 2026.

### Estados financieros mensuales (segmentos 1, 2, 3 y mutualistas, 6 dígitos)

| Año | `download_id` | Zip (bytes) | Archivo dentro del zip | Última modificación |
|---|---|---|---|---|
| 2026 | 3258 | 22 403 995 | `2026_EEFF-Men.txt` | 2026-11-16 |
| 2025 | 2773 | 26 834 720 | `EEFF MEN 2025.txt` | 2026-02-18 |
| 2024 | 2330 | 26 368 191 | `EEFF MEN 2024.txt` | 2025-06-03 |
| 2023 | 1387 | 25 372 918 | `EEFF MEN 2023.txt` | 2024-02-19 |
| 2022 | 1818 | 26 287 814 | `EEFF MEN 2022.txt` | 2023-02-22 |
| 2021 | 895 | 24 930 288 | `2021 EEFF MEN.txt` | 2022-11-02 |
| 2020 | 896 | 24 563 680 | `2020.csv` | 2022-11-02 |
| 2019 | 897 | 23 409 584 | `2019.csv` | 2022-11-02 |
| 2018 | 898 | 22 409 237 | `2018.csv` | 2022-11-02 |
| 2015 a 2017 | 899 | 63 217 401 | tres zips anidados: `2015 EEFF MEN.zip`, `2016 EEFF MEN.zip`, `2017 EEFF MEN.zip`, cada uno con `<año>.csv` | 2022-11-02 |

Total comprimido: 286 MB. Cada año descomprimido pesa entre 317 MB (2015) y 418 MB (2025).

### Volumen de crédito mensual

| Año | `download_id` | Zip (bytes) | Archivo dentro del zip | Última modificación |
|---|---|---|---|---|
| 2026 | 3277 | 35 025 854 | `2026-VOL-MEN.txt` | 2026-11-30 |
| 2025 | 2837 | 40 493 188 | `2025-VOL-MEN.txt` | 2026-05-04 |
| 2024 | 2346 | 33 221 745 | `2024.csv` | 2025-02-28 |
| 2023 | 1866 | 42 096 410 | `2023.csv` | 2024-03-05 |
| 2022 | 1143 | 44 333 425 | `2022 Volumen_Men.txt` | 2023-02-28 |
| 2021 | 1068 | 38 158 245 | `2021 Volumen Men.csv` | 2022-11-02 |
| 2020 | 1075 | 26 911 907 | `2020 Volumen Men.csv` | 2022-11-02 |
| 2019 | 1080 | 32 272 187 | `2019 Volumen Men.csv` | 2022-11-02 |
| 2018 | 1082 | 30 567 971 | `2018 Volumen Men.csv` | 2022-11-02 |
| 2015 a 2017 | 1085 | 54 788 125 | `2015 Volumen Men.csv`, `2016 Volumen Men.csv`, `2017 Volumen Men.csv` | 2022-11-02 |

Total comprimido: 378 MB. Descomprimido, un año ocupa entre 178 MB (2015, de febrero a diciembre) y 617 MB (2021).

## Estados financieros: formato

Siete columnas en todos los años. El separador cambia en 2022 y el decimal en 2023:

| | 2015 a 2021 | 2022 | 2023 a 2026 |
|---|---|---|---|
| Codificación | UTF-8 con BOM | UTF-8 sin BOM | UTF-8 sin BOM |
| Separador | `;` | tabulación | tabulación |
| Comillas | ninguna | todos los campos menos el saldo | todos los campos menos el saldo |
| Encabezados | `FECHA_DE_CORTE;SEGMENTO;RUC;RAZON_SOCIAL;CUENTA;DESCRIPCION_CUENTA;SALDO_USD` | `FECHA DE CORTE`, `SEGMENTO`, `RUC`, `RAZON SOCIAL`, `CUENTA`, `DESCRIPCION CUENTA`, `SALDO (USD)` | como 2022 |
| Separador decimal | punto (`8147036.62`) | punto | coma (`57447484,02`) |
| Saldos vacíos | no hay | no hay | sí |
| Fin de línea | CRLF | CRLF | CRLF |

El separador decimal y los saldos vacíos se comprobaron en todo el histórico cargado: ningún año mezcla punto y coma, y todos los saldos no vacíos se convierten a número.

- Fecha de corte: `AAAA-M-D` sin ceros a la izquierda (`2026-4-30`), siempre el último día del mes.
- RUC: 13 dígitos, como texto (conserva el cero inicial).
- Cuenta: códigos de 1, 2, 4 y 6 dígitos en la misma columna. Cada entidad reporta cada mes todo el catálogo, incluidas las cuentas en cero (unas 1190 filas por entidad y mes en 2026).
- Saldo vacío: aparece desde 2023, entre 99 846 (2026, diez meses) y 120 041 (2025) por año. En 2026 se concentra en 52 cuentas (13 de 4 dígitos y 39 de 6), por ejemplo 110515, 120205, 160910 y 7409.
- Los textos traen tildes desde 2023 (`DE 1 A 30 DÍAS`) y no las traen antes (`DE 1 A 30 DIAS`).

### Perfil del histórico

Datos de `raw.estados_financieros` tras cargar todo el histórico (descarga del 15 de diciembre de 2026): 32 959 477 filas, de febrero de 2015 a octubre de 2026 (141 meses), 242 entidades distintas.

| Año | Filas | Meses | Entidades (RUC) | Cuentas distintas |
|---|---|---|---|---|
| 2015 | 2 431 950 | 11 (febrero a diciembre) | 152 | 1550 |
| 2016 | 2 672 200 | 12 | 147 | 1550 |
| 2017 | 2 620 648 | 12 | 154 | 1523 |
| 2018 | 2 715 152 | 12 | 156 | 1523 |
| 2019 | 2 803 810 | 12 | 166 | 1534 |
| 2020 | 2 936 511 | 12 | 169 | 1534 |
| 2021 | 2 839 326 | 12 | 181 | 1539 |
| 2022 | 2 821 505 | 12 | 189 | 1321 |
| 2023 | 2 788 774 | 12 | 205 | 1211 |
| 2024 | 2 916 104 | 12 | 209 | 1211 |
| 2025 | 2 954 291 | 12 | 210 | 1214 |
| 2026 | 2 459 206 | 10 (enero a octubre) | 208 | 1214 |

- Sin duplicados de fecha de corte, RUC y cuenta en todo el histórico, y todas las fechas de corte son fin de mes.
- En 2026 cada RUC tiene una sola razón social, y 4 RUC cambian de segmento durante el año.
- Valores de segmento: `SEGMENTO 1`, `SEGMENTO 2`, `SEGMENTO 3` y `SEGMENTO 1 MUTUALISTA`. Las mutualistas aparecen desde 2017; el diccionario indica mayo de 2017.
- Entidades en el último mes de cada año:

| Segmento | dic. 2015 | dic. 2018 | oct. 2026 |
|---|---|---|---|
| Segmento 1 | 24 | 30 | 44 |
| Segmento 1 mutualista | | 4 | 4 |
| Segmento 2 | 35 | 40 | 66 |
| Segmento 3 | 86 | 80 | 92 |

- La página del portal dice que la base incluye a la Caja Central FINANCOOP y a la CONAFIPS, pero no aparecen en los archivos de 2018, 2025 ni 2026.

### Jerarquía de cuentas

En 2026, cada cuenta de 1 y 2 dígitos es igual a la suma de sus hijas en el 100 % de los casos. En las de 4 dígitos se cumple en 357 173 de 357 178; las 5 excepciones son de la cuenta 1902.

### Identidad contable

Verificada con tolerancia de 1 USD en las 24 412 combinaciones de entidad y mes del histórico:

- De enero a noviembre: activo + gastos = pasivo + patrimonio + ingresos (1 + 4 = 2 + 3 + 5).
- En diciembre: activo = pasivo + patrimonio (1 = 2 + 3). El resultado del año ya está cerrado dentro del patrimonio, pero las cuentas 4 y 5 siguen reportando los acumulados del año, así que el resultado anual se puede calcular como 5 − 4 también en diciembre.

Hay una sola excepción: el RUC 1891723241001 en febrero de 2015, con patrimonio negativo, cumple 1 = 2 + 3 en lugar de la forma general (diferencia de 39 355,57 USD). El test de cuadratura de la fase 4 la tiene que tratar como excepción conocida. Ese mismo mes la entidad reporta la cuenta 14 sin su desglose por tipo de crédito, así que su mezcla de cartera no suma 1.

### Cambios del catálogo en la cartera (cuenta 14)

La numeración de la cuenta 14 por estado se mantiene entre 2015 y 2026: 1401 a 1424 por vencer, 1425 a 1448 que no devenga intereses, 1449 a 1472 vencida, 1473 a 1489 crédito educativo en sus tres estados y 1499 provisiones. La segmentación del crédito cambió en dos pasos:

- Desde mayo de 2021 desaparecen las cuentas de crédito productivo, comercial ordinario y consumo ordinario de cada bloque (1405 a 1407, 1413 a 1415, 1421 a 1423, 1429 a 1431, 1437 a 1439, 1445 a 1447, 1453 a 1455, 1461 a 1463 y 1469 a 1471). Su último reporte es de abril de 2021.
- Desde enero de 2023 cambian los nombres de las que siguen: 1401 pasa de "comercial prioritario" a "productivo", 1402 de "consumo prioritario" a "consumo" y 1408 de "vivienda de interés público" a "vivienda de interés social y público". Hasta diciembre de 2022 la 1401 conserva el nombre anterior.

Las fechas de vigencia de `mapeo_cuentas.csv` se fijan con estos cortes en la fase 4.

### Saltos en la serie de morosidad

La morosidad del sistema pasa de 4,01 % en diciembre de 2022 a 6,00 % en enero de 2023, un salto de 2 puntos en un mes que no aparece en ningún otro tramo de la serie. Además, la morosidad baja en casi todos los diciembres (por ejemplo, de 8,87 % en noviembre de 2024 a 7,99 % en diciembre).

Revisión por estado de la cartera (suma del sistema, millones de USD):

| Corte | Por vencer (1401 a 1424) | No devenga intereses (1425 a 1448) | Vencida (1449 a 1472) | Activos castigados (7103) |
|---|---|---|---|---|
| nov. 2022 | 17 064,6 | 545,8 | 245,9 | 686,6 |
| dic. 2022 | 17 228,4 | 495,0 | 224,2 | 742,7 |
| ene. 2023 | 17 026,6 | 828,3 | 259,5 | 751,1 |
| nov. 2024 | 17 557,9 | 1 249,7 | 458,5 | 1 209,8 |
| dic. 2024 | 17 626,1 | 1 080,1 | 449,6 | 1 234,9 |
| ene. 2025 | 17 613,2 | 1 093,2 | 471,8 | 1 254,2 |

- En enero de 2023 la cartera que no devenga intereses sube 67 % en un mes (333 millones), mientras la por vencer baja 200 millones y la vencida sube 35. Es una reclasificación de cartera por vencer a cartera que no devenga intereses, compatible con un cambio en la norma de clasificación vigente desde ese mes. No se identificó la resolución; el análisis trata enero de 2023 como un quiebre estructural de la serie de morosidad.
- En casi todos los diciembres baja la cartera que no devenga intereses y vuelve a subir en enero. Los activos castigados crecen algo más en diciembre que en los meses vecinos, así que los castigos de fin de año explican parte de la baja; el resto apunta a gestión de cartera al cierre del ejercicio. El análisis compara meses iguales entre años para no confundir esa estacionalidad con una tendencia.

## Volumen de crédito: formato

Veintisiete columnas en todos los años: tipo de operación, estado de la operación, segmento, seis niveles de actividad económica, cantón, código DPA, parroquia, provincia, fecha de corte, tipo de crédito general, instrucción, sexo, destino financiero, rango de edad, rango de monto, rango de plazo, tipo de persona, tipo de crédito, número de sujetos de crédito, número de operaciones y monto concedido (USD).

No hay RUC ni razón social: la base no identifica a la entidad, solo su segmento.

Cambian los nombres, el orden de las columnas y el formato:

| Años | Separador | Comillas | BOM | Encabezados | Fecha de corte |
|---|---|---|---|---|---|
| 2015 a 2020 | `;` | no | sí | sin espacios (`FECHADECORTE`, `MONTOCONCEDIDO_USD`), con la fecha en la primera columna | `28/02/2015` |
| 2021 | `;` | no | sí | sin espacios, en el orden de los años recientes | `31/05/2021` |
| 2022 | tabulación | sí | no | con espacios (`CODIGO DPA`, `MONTO CONCEDIDO (USD)`) | `"31/01/2022"` |
| 2023 y 2024 | tabulación | no | no | con espacios | `31/01/2024` |
| 2025 y 2026 | tabulación | sí, salvo números y fecha | no | con espacios; `CODIG DPA` sin la O | `2026-01-31 00:00:00,000` |

- El monto concedido usa coma decimal en 2026.
- Los niveles de actividad económica sin dato vienen como cadena vacía (desde 2022) o como un espacio (hasta 2021).
- En la primera fila de 2015 a 2020 el código DPA tiene 4 dígitos (cantón, `1701`); desde 2021 tiene 6 (parroquia, `170118`). Se confirma en todo el archivo al cargar volumen de crédito.

### Perfil de 2026

- 840 423 filas, de enero a octubre de 2026, entre 76 632 y 91 370 por mes.
- Monto concedido mensual entre 803 y 998 millones de USD; entre 88 968 y 106 903 operaciones por mes.
- Segmentos: los mismos cuatro valores que en estados financieros.
- Tipo de operación: un solo valor, `CARTERA DE CREDITOS(cuenta 14, excepto tarjetas de crédito)`.
- Estado de la operación: `Original` y `Novada`.
- Tipo de crédito general: consumo, microcrédito, inmobiliario, vivienda de interés social y público, productivo y educativo. El tipo de crédito detallado tiene 11 valores. En 2015 a 2020 aparecen las categorías anteriores (`Consumo prioritario`, `Microcrédito`).
- Geografía: 24 provincias, 219 cantones y 1227 códigos DPA, sin provincias vacías.
- Hay 31 401 combinaciones de las 24 columnas descriptivas que se repiten en varias filas. Los datos están agregados por alguna dimensión que no se publica (probablemente la entidad), así que staging debe sumar las métricas por las columnas descriptivas.

### Histórico cargado

Datos de `raw.volumen_credito` tras cargar todo el histórico (descarga del 15 de diciembre de 2026): 10 291 641 filas, de febrero de 2015 a octubre de 2026.

| Archivo | Filas | Monto | Código DPA |
|---|---|---|---|
| 2015 | 523 906 | enteros; 26 175 filas en blanco | 3 o 4 dígitos (cantón, sin cero inicial) |
| 2016 | 662 980 | decimal con punto | 3 o 4 dígitos |
| 2017 a 2020 | 768 854 a 857 408 por año | decimal con punto | 4 dígitos (cantón) |
| 2021 a 2026 | 840 423 a 1 106 448 por año | decimal con coma | 6 dígitos (parroquia) |

- Las fechas vienen como `dd/mm/aaaa` hasta 2024 y como `aaaa-mm-dd 00:00:00,000` desde 2025; todas son fin de mes y cada año tiene sus 12 meses (2015 desde febrero).
- En 2015 cerca del 12 % de las operaciones de cada mes (96 403 en el año) vienen sin monto. El monto concedido de 2015 está subestimado y no se puede recuperar.
- En 2023 y 2024 aparecen 30 431 filas del `SEGMENTO 5` (unas 32 000 operaciones), fuera del alcance; staging las excluye.
- El código DPA `-99` (2015 y 2016, 4480 filas) corresponde a provincia y cantón "NO DEFINIDO". También aparece una fila con provincia "ZONA NO DELIMITADA".
- El código de cantón (los 4 primeros dígitos del DPA, con el cero inicial restituido) identifica un solo cantón en todo el periodo: 222 cantones más el no definido. La parroquia solo se puede identificar desde 2021.
- Tipos de operación: además de la cartera 14 (originales y novadas), hay diferimientos por la emergencia sanitaria de 2020 (9981 filas), reprogramaciones por la Ley Orgánica de Apoyo Humanitario (205), cartera adquirida de entidades liquidadas (130) y dos filas de aplicación de resoluciones de 2024 y 2025.
- Tipos de crédito: hasta abril de 2021 se publica la segmentación anterior (comercial prioritario y ordinario, consumo prioritario y ordinario, microcrédito sin subsegmento hasta 2016, vivienda hasta 2016) y después la vigente (productivo, consumo, microcrédito minorista, de acumulación simple, de acumulación ampliada y agrícola y ganadero, inmobiliario, vivienda de interés social y público, educativo). `dbt/seeds/homologacion_tipo_credito.csv` asigna cada tipo publicado a una categoría estable.
- En 2026 las secciones de actividad económica de la base terminan en punto (`CONSTRUCCION.`), salvo las categorías no productivas (`CONSUMO - NO PRODUCTIVO`); el boletín las escribe sin punto.

### Comparación con los boletines de volumen de crédito

El panel "Volumen de crédito mensual" de "Resumen Reportes" publica boletines en Excel por segmento, con el monto, las operaciones y los sujetos por entidad y actividad económica de cada mes del año. Comparando enero a octubre de 2026:

- El boletín del segmento 1 incluye a la CONAFIPS y a la Caja Central FINANCOOP, entidades de segundo piso que la base no trae. Solo la CONAFIPS concedió 63,8 millones de USD en octubre de 2026.
- Sin ellas, la base queda por debajo del boletín en todos los segmentos: entre 1,7 % y 3,4 % en el segmento 1 (6 % en octubre), entre 0,4 % y 1,0 % en el segmento 2, entre 0,3 % y 1,4 % en el segmento 3 y entre 0,1 % y 0,6 % en mutualistas. El faltante se reparte entre todas las actividades económicas.
- La base no identifica a la entidad, así que no se puede saber qué operaciones faltan. Los análisis de composición (por tipo de crédito o provincia) no se ven afectados en proporción; los montos absolutos de la base están por debajo de los publicados.

## Información geográfica

- Estados financieros: no trae ubicación de la entidad.
- Volumen de crédito: trae provincia, cantón, parroquia y código DPA del lugar donde se concedió el crédito. El cantón está disponible en todo el periodo; la parroquia, desde 2021.

Con esto se puede analizar por provincia la colocación de crédito (montos, operaciones, tipos), pero no los indicadores financieros de las entidades. Para ubicar cada entidad haría falta el catastro de la SEPS, que la metodología cita como fuente de la ubicación de la oficina matriz.

## Calendario de publicación

Según el calendario estadístico (https://estadisticas.seps.gob.ec/index.php/calendario-estadistico/) de 2026:

- La base de estados financieros de un mes se publica hacia el día 15 del mes siguiente. La de diciembre sale el 21 de enero.
- La base de volumen de crédito se publica el último día del mes siguiente. La de diciembre sale hacia el 9 de febrero.

Las fechas de modificación de los archivos coinciden: el zip de estados financieros de 2026, con datos hasta octubre, es del 16 de noviembre, y el de volumen de crédito, también hasta octubre, del 30 de noviembre.

## Documentos revisados

- Diccionario de variables de estados financieros mensuales: siete variables, datos desde febrero de 2015, cuentas del Catálogo Único de Cuentas a 1, 2, 4 y 6 dígitos. El catálogo vigente está en https://www.seps.gob.ec/catalogo-unico-de-cuentas-esfps/.
- Metodología de la operación estadística del SFPS, versión 2.0: periodicidad mensual, publicación según el calendario estadístico y lista de indicadores oficiales (morosidad por tipo de crédito, cobertura, eficiencia, ROA, ROE, intermediación, liquidez y solvencia). Las fórmulas están en la "Ficha metodológica de indicadores", que se consulta en la fase 4.
- Ficha metodológica de indicadores financieros, versión 3.0 (julio de 2026): fórmula, cuentas y sintaxis SPSS de cada indicador oficial. Es la fuente de `dbt/seeds/mapeo_cuentas.csv` (ver `docs/diccionario_indicadores.md`). Separa los cálculos de cartera hasta abril de 2021 y desde mayo de 2021, igual que los datos. Se descargó de la tabla "Documentación Adicional" del portal, que se carga desde `admin-ajax.php` (permitido por `robots.txt`).
- La misma tabla enlaza una versión 4.0 de la metodología de la operación estadística (agosto de 2026), posterior a la 2.0 revisada aquí.
- El diccionario de la base de volumen de crédito no figura en el HTML de la página (la tabla de documentación se carga con JavaScript). La estructura de esa base se documentó a partir de los datos.

## Boletines financieros (validación)

El panel "Estados Financieros Mensuales" de la sección "Resumen Reportes" del portal publica un zip por año con boletines en Excel con macros (`.xlsm`): uno por segmento, uno de mutualistas y los de FINANCOOP y CONAFIPS. Los años cerrados traen el boletín de diciembre; el año en curso, el del último mes; 2021 trae además abril. Desde 2019 hacia atrás hay un solo zip con boletines anuales.

La hoja de indicadores ("5. INDICADORES FINANCIEROS" desde 2022, "INDICADORES FINANCIEROS" antes) tiene una columna por entidad y una columna final `VT_TOTAL SEGMENTO N` (o `VT_TOTAL MUTUALISTAS`), con la fecha de corte como número de serie de Excel sobre los encabezados. Hasta 2021 las etiquetas están en la columna B; desde 2022, en la A. Los valores de `dbt/seeds/validacion_boletines.csv` salen de esa columna total.

Observaciones:

- La base de estados financieros no trae a la Cooperativa Armada Nacional (RUC 0990258953001) en diciembre de 2021, aunque sí en noviembre de 2021 y enero de 2022. El boletín actualizado de ese mes la incluye.
- En abril de 2021 el boletín del segmento 3 tiene 83 entidades y la base 84.
- Para el ROA por segmento, la SEPS promedia el activo total del segmento con la composición de cada mes, de modo que una entidad que cambia de segmento durante el año queda repartida entre los dos.

## Diferencias con la especificación

Aprobadas el 15 de diciembre de 2026 y aplicadas en `docs/especificacion.md`. El detalle de cada decisión está en `docs/decisiones.md`.

1. Los archivos son anuales y acumulan los meses del año. La extracción trabaja por archivo anual, detecta cambios con `ETag`, `Last-Modified` y tamaño, y la carga reemplaza todas las filas del archivo.
2. El formato cambia entre años. La carga detecta separador, BOM y comillas por archivo, normaliza los nombres de columna y deja los valores intactos; staging interpreta los formatos de fecha y de decimal.
3. El zip de 2015 a 2017 de estados financieros contiene zips anidados y se descomprime en dos niveles.
4. Volumen de crédito no identifica a la entidad. `fct_volumen_credito` queda por mes, segmento, tipo de crédito y geografía, y la mezcla de cartera por entidad (P4, H2) se calcula con las cuentas 14 de estados financieros.
5. La pregunta por provincia se responde para la colocación de crédito; `dim_geografia` sale de volumen de crédito.
6. La cuadratura contable usa 1 + 4 = 2 + 3 + 5 de enero a noviembre y 1 = 2 + 3 en diciembre, con tolerancia de 1 USD.
7. Las mutualistas forman parte del grupo de pares del segmento 1 para percentiles, alertas y puntaje CAMEL.
8. El pipeline mensual corre el día 22.
9. Cada ejecución mensual descarga todo el histórico; `data/raw` no se conserva entre ejecuciones.
