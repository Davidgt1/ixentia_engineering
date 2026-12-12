# Criterios de baja tensión usados por los agentes

Fuente: REBT e ITC, Código electrónico del BOE, edición de 3 de septiembre de 2025. La página es la impresa en esa edición. Este resumen orienta; manda el texto del reglamento.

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

La caída de tensión se calcula con todos los aparatos que puedan funcionar a la vez. La de la instalación interior puede compensarse con la de la derivación individual (ITC-BT-19, 2.2.2).

## Protección y tierra

- Diferencial de corriente asignada ≤ 30 mA como protección complementaria contra contactos directos (ITC-BT-24, apartado 3.5, p. 154).
- La resistencia de tierra no debe permitir tensiones de contacto superiores a 24 V en local conductor ni a 50 V en los demás casos (ITC-BT-18, apartado 9, p. 123).

## Viviendas (ITC-BT-25)

Electrificación básica con circuitos C1 iluminación, C2 tomas de uso general y frigorífico, C3 cocina y horno, C4 lavadora, lavavajillas y termo, C5 tomas de baño y cocina (apartado 2.3.1, p. 166).

## Pública concurrencia (ITC-BT-28)

Se aplica, cualquiera que sea su ocupación, a locales de espectáculos (cines, teatros, auditorios…) y a templos, museos, salas de conferencias, hoteles, bares, restaurantes y similares, entre otros (apartado 1, p. 184). Un edificio sociocultural con auditorio entra aquí, y por la ITC-BT-04 necesita proyecto siempre.

## Fórmulas que usa la estimación preliminar de Ixentia

La estimación del agente de cálculo no sustituye a Caneco ni a un cálculo firmado. Usa:

- Intensidad: monofásica `I = P / (U · cos φ)`, trifásica `I = P / (√3 · U · cos φ)`, con cos φ = 0,9 si no hay dato.
- Caída de tensión en cobre a 70 °C (γ = 48 m/Ω·mm²): monofásica `ΔU = 2 · L · P / (γ · S · U)`, trifásica `ΔU = L · P / (γ · S · U)`. En porcentaje, `ΔU / U · 100`.
- Secciones normalizadas: 1,5, 2,5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120, 150, 185, 240 mm².

La intensidad admisible de cada sección depende del método de instalación (UNE-HD 60364-5-52, con licencia). La estimación solo comprueba caída de tensión y relación entre protección e intensidad de empleo; la admisible queda como comprobación pendiente para Caneco.
