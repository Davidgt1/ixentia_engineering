# Criterios de baja tensión usados por los agentes

Fuente: REBT e ITC, Código electrónico del BOE, edición de 3 de septiembre de 2025 (`REGLAMENTOS/reglamento.pdf`, 294 páginas, 52 ITC). La página es la impresa en esa edición. Este resumen orienta; manda el texto del reglamento.

Cada criterio indica su origen. **REBT** es obligatorio y se puede citar. **UNE** es una norma con licencia que no está ingerida: se nombra, pero no se cita con página. **Práctica** es lo que hacen los proyectos de referencia (`patrones_proyectos_tipo.md`): orienta y no obliga.

## Cuándo hace falta proyecto (ITC-BT-04, apartado 3.1, p. 51)

| Instalación | Necesita proyecto si |
| --- | --- |
| Edificios de viviendas, locales comerciales y oficinas que no sean de pública concurrencia | P > 100 kW por caja general de protección |
| Viviendas unifamiliares | P > 50 kW |
| Aparcamientos con ventilación forzada | Siempre |
| Aparcamientos con ventilación natural | Más de 5 plazas |
| Locales de pública concurrencia | Siempre (sin límite) |

Por debajo de esos umbrales basta la Memoria Técnica de Diseño en el impreso de la comunidad autónoma (ITC-BT-04, apartado 2.2, p. 50).

## Previsión de cargas (ITC-BT-10)

- Locales comerciales y oficinas: mínimo 100 W/m² y planta, con un mínimo de 3450 W a 230 V por local y simultaneidad 1 (apartado 3.3, p. 97).

## Caídas de tensión máximas

| Tramo | Límite | Referencia |
| --- | --- | --- |
| Línea general de alimentación, contadores totalmente centralizados | 0,5 % | ITC-BT-14, apartado 3, p. 108 |
| Línea general de alimentación, centralizaciones parciales | 1 % | ITC-BT-14, apartado 3, p. 108 |
| Derivación individual, contadores concentrados en más de un lugar | 0,5 % | ITC-BT-15, apartado 3, p. 111 |
| Derivación individual, contadores totalmente concentrados | 1 % | ITC-BT-15, apartado 3, p. 111 |
| Derivación individual de un único usuario sin línea general | 1,5 % | ITC-BT-15, apartado 3, p. 111 |
| Instalación interior de viviendas | 3 % | ITC-BT-19, apartado 2.2.2, p. 126 |
| Otras instalaciones interiores: alumbrado | 3 % | ITC-BT-19, apartado 2.2.2, p. 126 |
| Otras instalaciones interiores: demás usos | 5 % | ITC-BT-19, apartado 2.2.2, p. 126 |

La caída de tensión se calcula con todos los aparatos que puedan funcionar a la vez. La de la instalación interior puede compensarse con la de las derivaciones individuales, "de forma que la caída de tensión total sea inferior a la suma de los valores límites especificados para ambas" (REBT, ITC-BT-19, 2.2.2, p. 126).

Práctica: con contadores totalmente concentrados (derivación individual 1 %), los seis proyectos justifican una caída total inferior al 4 % en alumbrado y al 6 % en fuerza. Es la suma 1 % + 3 % y 1 % + 5 %. Si la derivación tiene otro límite, la suma cambia.

## Protección contra sobreintensidades

| Comprobación | Origen |
| --- | --- |
| Ib ≤ In ≤ Iz (intensidad de empleo, nominal del dispositivo, admisible del cable) | UNE-HD 60364-4-43; práctica en los seis proyectos |
| I2 ≤ 1,45 · Iz (corriente de funcionamiento convencional) | UNE-HD 60364-4-43. **No aparece en el texto del REBT**: no citarlo como REBT |
| Poder de corte ≥ Icc máxima en el punto de instalación | UNE-HD 60364-4-43; práctica |
| El dispositivo dispara con la Icc mínima antes de que el cable alcance su límite térmico | UNE-HD 60364-4-43; práctica |
| Selectividad entre protecciones | Práctica (tablas de Caneco) |

El REBT trata la protección contra sobreintensidades en la ITC-BT-22; las fórmulas anteriores no salen de su texto. La intensidad admisible del cable depende del método de instalación (UNE-HD 60364-5-52).

## Protección y tierra

- Diferencial de corriente asignada ≤ 30 mA como protección complementaria contra contactos directos (ITC-BT-24, apartado 3.5, p. 154).
- La resistencia de tierra no debe permitir tensiones de contacto superiores a 24 V en local conductor ni a 50 V en los demás casos (ITC-BT-18, apartado 9, p. 123).
- Práctica: esquema TT en los seis proyectos, con suministro trifásico a 400 V.

## Viviendas (ITC-BT-25)

Electrificación básica con circuitos C1 iluminación, C2 tomas de uso general y frigorífico, C3 cocina y horno, C4 lavadora, lavavajillas y termo, C5 tomas de baño y cocina (apartado 2.3.1, p. 166).

## Pública concurrencia (ITC-BT-28)

Se aplica, cualquiera que sea su ocupación, a locales de espectáculos (cines, teatros, auditorios…) y a templos, museos, salas de conferencias, hoteles, hostales, bares, cafeterías, restaurantes y similares, entre otros (apartado 1, p. 184). Un bar o un restaurante es siempre pública concurrencia y, por la ITC-BT-04, necesita proyecto.

Otros locales (consultorios médicos, establecimientos comerciales, oficinas con presencia de público…) solo entran si la ocupación prevista supera las 50 personas. Para este fin la ocupación se calcula como **1 persona por cada 0,8 m² de superficie útil**, sin contar pasillos, repartidores, vestíbulos y servicios (apartado 1, p. 184).

Práctica: los proyectos calculan el aforo con las densidades del CTE DB-SI, que sirven para evacuación. Para decidir si aplica la ITC-BT-28 manda el criterio del REBT (0,8 m² por persona). En un comercio pequeño pueden salir resultados distintos. En la óptica y en el centro de audífonos de referencia la cuenta del REBT supera las 50 personas; el detalle está en `patrones_proyectos_tipo.md`.

### Alumbrado de seguridad

- Alumbrado de evacuación: 1 lux a nivel del suelo en los recorridos de evacuación y 5 lux en los equipos de protección contra incendios de uso manual y en los cuadros de alumbrado. Debe funcionar al menos una hora tras el fallo de la alimentación normal (apartado 3.1.1, p. 186).
- Alumbrado ambiente o antipánico: también al menos una hora (apartado 3.1.2, p. 187).

## Fórmulas que usa la estimación preliminar de Ixentia

La estimación del agente de cálculo no sustituye a Caneco ni a un cálculo firmado. Usa:

- Intensidad: monofásica `I = P / (U · cos φ)`, trifásica `I = P / (√3 · U · cos φ)`, con cos φ = 0,9 si no hay dato.
- Caída de tensión en cobre a 70 °C (γ = 48 m/Ω·mm²): monofásica `ΔU = 2 · L · P / (γ · S · U)`, trifásica `ΔU = L · P / (γ · S · U)`. En porcentaje, `ΔU / U · 100`.
- Secciones normalizadas: 1,5, 2,5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240 mm².

La intensidad admisible de cada sección depende del método de instalación (UNE-HD 60364-5-52, con licencia). La estimación solo comprueba caída de tensión y relación entre protección e intensidad de empleo; la admisible queda como comprobación pendiente para Caneco.

Los proyectos de referencia calculan en Caneco BT (versiones 5.12 a 5.15). Su informe trae la ficha de suministro, el balance de potencias, la arborescencia, los unifilares y, por circuito: Ib, Iz, In, regulación, Icu, Ik3 máx, Ik2 mín, Ik1 mín, ΔU, cable, longitud y método de instalación. Un cálculo de Ixentia no está terminado hasta tener esos valores de una herramienta registrada.
