# Patrones por tipo de instalación

Los patrones dependen de la familia de instalación. Esta guía separa la tipología del uso, de las condiciones especiales, de los sistemas, de la normativa a evaluar, de los agentes y de los entregables. Clasificar un proyecto en una familia no declara que la instalación cumpla el REBT.

El catálogo de tipos es una taxonomía de trabajo, no una lista legal cerrada. Las familias se solapan: un local comercial puede ser, además, de pública concurrencia, y llevar cocina, alumbrado de emergencia o recarga. Las ITC de cada familia son orientativas. Manda el texto oficial vigente y lo que tenga el expediente.

Alcance actual: solo se redactan proyectos de pública concurrencia. Esa es la única familia con proyectos de referencia, con patrón de expediente y con premisas para empezar un expediente. Las premisas cambiarán con la familia. El resto queda estructurado para rellenarlo cuando haya un caso real. Hasta entonces no se copia este patrón, ni su lista de premisas, a otra familia.

Los PDF de `PROYECTOS/` y las fichas de `knowledge/generated/cases/` no van a Git: contienen datos de clientes y del autor. Aquí no hay nombres, direcciones ni marcas.

Un proyecto tipo es un ejemplo, no una norma. Lo que se describe como práctica se vuelve a comprobar en cada expediente.

## Familias

| Familia | Papel | Estado del patrón |
| --- | --- | --- |
| 1. Residencial y vivienda | Tipología | Reservado |
| 2. Comercial y terciario | Tipología. Puede solaparse con la 3 | Reservado, salvo que el caso sea de pública concurrencia |
| 3. Pública concurrencia | Uso que dispara la ITC-BT-28 | Activo. Seis proyectos |
| 4. Industrial y logística | Tipología | Reservado |
| 5. Aparcamientos y garajes | Tipología | Reservado |
| 6. Alumbrado | Sistema | Reservado |
| 7. Recarga de vehículos | Sistema | Reservado |
| 8. Generación y autoconsumo | Sistema | Reservado |
| 9. Suministro de seguridad | Sistema | Reservado |
| 10. Centros de datos | Tipología | Reservado |
| 11. Sanitaria y médica | Tipología. Puede solaparse con la 3 y con la ITC-BT-38 | Reservado |
| 12. Agrícola y ganadera | Tipología | Reservado |
| 13. Temporales, ferias y obras | Tipología | Reservado |
| 14. Emplazamientos especiales | Condición, no solo tipología | Reservado |
| 15. Automatización y gestión técnica | Sistema | Reservado |
| 16. Alta tensión, centros de transformación y líneas | Fuera del REBT ordinario | Reservado |
| 17. Otras infraestructuras | Tipología | Reservado |

En una familia reservada faltan, y no se inventan: subtipo con proyecto de referencia, premisas de arranque, condiciones especiales observadas, sistemas presentes, ITC comprobadas en un expediente, agentes que intervienen y lista de entregables.

## 1. Residencial y vivienda

Papel: tipología. Subgrupos a distinguir: vivienda (unifamiliar, piso, electrificación básica o elevada, reforma) y edificio (bloque, zonas comunes, garaje y trasteros vinculados).

ITC a evaluar: ITC-BT-10, 15, 16, 17, 25, 26 y 27. ITC-BT-52 si hay recarga. ITC-BT-40 si hay generación.

Patrón de expediente: sin proyectos de referencia. No se usa el índice de pública concurrencia. Agentes y entregables sin definir.

## 2. Comercial y terciario

Papel: tipología del local (tienda, oficina, consulta, gimnasio, hotel, restauración, taller de atención al público, entre otros). Ser comercial no decide la ITC-BT-28. Si el uso o la ocupación entran en pública concurrencia, el patrón es el de la familia 3.

ITC a evaluar cuando no sea pública concurrencia: ITC-BT-04 (proyecto solo si la potencia por caja general supera 100 kW), ITC-BT-10, 17, 18, 19, 21, 22, 23 y 24.

Patrón de expediente: sin proyectos de comercio que queden fuera de pública concurrencia. Los dos comercios de referencia están en la familia 3.

## 3. Pública concurrencia

Papel: uso. Es la plantilla activa. Hay que comprobar ocupación, alumbrado de emergencia, servicios de seguridad, suministro complementario y documentación. La pertenencia se valida caso por caso con la ITC-BT-28, apartado 1 (p. 184). No entra aquí todo lo que reciba clientes.

Subgrupos del catálogo, todavía sin proyecto de referencia salvo el indicado: espectáculos y actividades recreativas; reunión y actividades colectivas; educación; deporte y ocio; sanidad y atención; hostelería y restauración.

### Qué dice el REBT

Bares, cafeterías, restaurantes, hoteles, hostales y locales de espectáculos y reunión listados en el apartado 1 son de pública concurrencia sea cual sea el aforo. Por la ITC-BT-04 necesitan proyecto.

Comercios, oficinas con público y consultorios solo lo son si la ocupación prevista supera 50 personas. Esa ocupación es **1 persona por cada 0,8 m² de superficie útil**, sin contar pasillos, repartidores, vestíbulos y servicios. El aforo del CTE DB-SI sirve para evacuación y no decide esta ITC.

### Los seis proyectos de referencia

Seis locales receptores, de 83 a 316 páginas, suministro trifásico a 400 V, esquema TT, calculados con Caneco BT (5.12, 5.14 y 5.15). Cuatro son de restauración y dos de comercio. Los seis están redactados como pública concurrencia.

| Caso | Proyectos | Aforo CTE DB-SI | Pública concurrencia |
| --- | --- | --- | --- |
| Restauración (bar, restaurante) | 4 | 10 a 90 personas | Sí, siempre. El bar de 10 personas también |
| Óptica | 1 | 38 personas | Sí. La superficie de atención al público ya supera las 50 personas con la regla de 0,8 m² |
| Venta de audífonos | 1 | 18 personas | Sí, si las zonas con densidad de aforo cuentan como superficie útil. Con esa hipótesis son unas 55 personas |

**Óptica.** Local comercial. Superficie útil 210,76 m², en planta baja (92,81 m²), entreplanta (60,31 m²) y sótano (57,64 m²). El aforo del CTE suma 38 personas: atención al público 80,96 m² a 3 m² por persona (27), una zona de entreplanta de 10,10 m² a 3 m² (3) y otra zona de 7,62 m² a 1 m² (8). Con la regla del REBT, solo la atención al público de planta baja da 80,96 / 0,8 = 101 personas, por encima de 50. Es pública concurrencia. El proyecto lo afirma, aplica alumbrado de emergencia de una hora y cita la ITC-BT-28, aunque no muestra la cuenta de 0,8 m². El título de ese cálculo dice «aforo del centro auditivo»: es texto heredado de otra memoria. La portada y el objeto del proyecto dicen óptica.

**Venta de audífonos.** Local comercial. Aforo CTE de 18 personas, en dos zonas: 29,75 m² a 2 m² por persona (14) y 14,35 m² a 3 m² por persona (4). Esas dos zonas suman 44,10 m². A 0,8 m² por persona son 55, por encima de 50, siempre que ninguna de las dos sea pasillo, repartidor, vestíbulo o servicio. El proyecto lo redacta como pública concurrencia y tampoco muestra esa cuenta.

### Documentos del expediente

Los seis traen memoria, cálculos justificativos, estudio de seguridad y salud, pliego de condiciones, presupuesto y planos. Los esquemas unifilares salen en el informe de Caneco o en los planos. El estudio lumínico figura en el índice como anejo, y en dos de ellos el cálculo lumínico va incluido en el propio PDF.

### Índice de la memoria

Apartados del índice impreso de estos seis proyectos. Es la estructura de `templates/memoria_tecnica_bt.md` para pública concurrencia. No es el índice de las otras familias.

1. **Memoria**: titular de la instalación, objeto del proyecto, autor, emplazamiento, normativa aplicable.
2. **Descripción del local**: superficies útiles, cálculo de aforo, descripción de la instalación:
   - necesidades eléctricas;
   - acometida y contratación;
   - características de la instalación (derivación individual, cuadro general de distribución);
   - instalación interior (conductores, conexiones, tubos y canales, iluminación);
   - otros receptores;
   - iluminación de emergencia;
   - valor de eficiencia energética;
   - protección contra contactos directos e indirectos;
   - protección contra sobrecargas y cortocircuitos;
   - puesta a tierra;
   - conclusiones.
3. **Estudio lumínico** (anejo).
4. **Cálculos eléctricos**: fórmulas empleadas (densidades de corriente, caídas de tensión, cálculo de protecciones) y resultados obtenidos (informe de Caneco).
5. **Estudio de seguridad y salud**: objeto, normas, medidas técnicas, protecciones colectivas e individuales.
6. **Pliego de condiciones**: objeto, planos y revisiones, presupuestos, trabajos incluidos, alcance del suministro, normas, condiciones de servicio, calidad de materiales, montaje, ejecución.
7. **Presupuesto**: partidas y resumen.
8. **Planos**.

### Criterios que justifican estos seis

| Criterio | Origen |
| --- | --- |
| Caída interior 3 % alumbrado y 5 % fuerza, compensable con la derivación individual | REBT, ITC-BT-19, 2.2.2, p. 126 |
| Caída total < 4 % alumbrado y < 6 % fuerza (1 % de derivación individual + interior) | Práctica derivada de ITC-BT-19, 2.2.2 |
| Ib ≤ In ≤ Iz e I2 ≤ 1,45 · Iz | UNE-HD 60364-4-43 (no está en el REBT) |
| Poder de corte ≥ Icc máxima; disparo con Icc mínima | UNE-HD 60364-4-43 |
| Diferenciales de 30 mA | REBT, ITC-BT-24, 3.5, p. 154 |
| Alumbrado de emergencia con autonomía mínima de una hora | REBT, ITC-BT-28, 3.1.1, p. 186 |
| Aforo con CTE DB-SI | CTE (no ingerido). Para decidir la ITC-BT-28 manda 0,8 m² por persona |
| Valor de eficiencia energética de la instalación (VEEI) | CTE DB-HE 3 (no ingerido) |

ITC citadas por los seis: ITC-BT-10, 15, 17, 18, 19, 21, 24 y 28. En un restaurante hay que evaluar además, según el local, ITC-BT-22 y 23. El ejemplo de clasificación del catálogo no las da por aplicadas.

Sistemas vistos en estos expedientes: distribución interior, alumbrado normal y de emergencia, receptores de fuerza, puesta a tierra TT. Condición repetida: local de pública concurrencia. La cocina profesional, si el local la tiene, es una condición aparte y estos proyectos no dejan un patrón propio de ella.

### Lo que este patrón no autoriza

- Tratar como pública concurrencia un comercio u oficina sin hacer la cuenta de 0,8 m², o fiarse solo del aforo del CTE.
- Exigir alumbrado de emergencia de una hora, o proyecto sin umbral de potencia, a una familia que no sea esta.
- Copiar este índice de memoria, ni las premisas de arranque de abajo, a vivienda, industria, aparcamiento o alta tensión.

### Premisas para empezar un expediente de esta familia

Las premisas dependen de la familia. Esta es la única lista escrita. Las demás familias no tienen la suya y no se arranca un expediente con esta.

El asistente la pide en un proyecto sin circuitos. Lo que el usuario no diga, lo pregunta. No inventa potencias, longitudes ni luminarias, y no declara que la instalación cumpla el REBT.

1. **Objeto.** Qué quiere el cliente, en una frase. Es lo que manda el diseño, tanto en legalización como en ejecución.
2. **Trámite.** Legalización o ejecución. En legalización la instalación ya está en marcha y llegan el unifilar y los planos; el trabajo es adaptarlos y decir si cumplen y qué hay que cambiar. En ejecución hay que diseñar, sabiendo que el instalador puede cambiar el cuadro después.
3. **Uso, dentro de esta familia.** Bar, restaurante, cafetería u hostelería: pública concurrencia sea cual sea el aforo. Comercio, oficina u óptica: solo si se aporta la superficie de atención al público, porque la ITC-BT-28 se decide a 0,8 m² por persona y no con el aforo del CTE.
4. **Titular** de la instalación.
5. **Ingeniero** que firma.
6. **Referencia catastral.**
7. **Emplazamiento** (municipio).
8. **Suministro.** 230 V monofásico o 400 V trifásico, y tierra TT, TN o IT. Los seis proyectos de referencia son 400 V, trifásicos y TT; eso no se copia si el usuario no lo dice.
9. **Superficie útil.** Si el uso es comercio u oficinas, también la de atención al público, sin pasillos, repartidores, vestíbulos ni servicios.
10. **Coeficiente de simultaneidad** que indica el encargo, según cómo vayan a funcionar unos equipos y otros. Sirve para la cifra orientativa a contratar. No reduce la potencia de los circuitos y no es un resultado del REBT.
11. **Iluminación.** Sí o no, si arquitectura ya dio la distribución. Ellos deciden cómo se ve; el ingeniero dice si cumple. Aquí no se inventan luminarias ni se calcula el estudio lumínico.
12. **Emergencias.** Sí o no, si el alumbrado de emergencia ya está definido. En estos proyectos es lo que más suele fallar. Un sí no declara el cumplimiento de la ITC-BT-28.
13. **Planos.** Sí o no, si hay plano de planta con mecanismos, alumbrado, superficies y ubicación. El agente de CAD solo genera el unifilar.
14. **Receptores.** Al menos uno, con nombre, potencia en vatios y longitud en metros. Hornos, cocinas y el resto salen de la documentación de equipos del cliente. Sin esa lista no hay balance de potencias ni potencia a contratar.

Con la lista completa, el expediente crea el cuadro general y un circuito por receptor, sin sección ni protección. Los especialistas se llaman en orden y reescriben `proyecto.md`. En pantalla el expediente se parte en siete: memoria, normativa, cálculos, alumbrado, planos, presupuesto y revisión. El estudio de seguridad y salud, el pliego, el estudio lumínico y el VEEI no tienen agente: no se inventa su contenido. Las secciones y las protecciones quedan como propuesta hasta que una persona las acepta.

### Lo que Ixentia todavía no produce, ni en esta familia

- Estudio lumínico y VEEI (no hay herramienta conectada).
- Informe de cálculo con Icc, selectividad y fichas de conformidad (Caneco está en modo mock).
- Estudio de seguridad y salud y pliego de condiciones (no hay agente que los redacte).
- Planos de planta (el agente de CAD solo genera el unifilar en DXF).

## 4. Industrial y logística

Papel: tipología. Subgrupos: producción (nave, taller, industria alimentaria o química, entre otras) y almacenamiento (almacén, cámara, logística).

ITC a evaluar: ITC-BT-04, 19, 22, 29, 30 y 47, según potencia, motores y riesgo de incendio o explosión. No se dan por aplicadas.

Patrón de expediente: sin proyectos de referencia. Agentes y entregables sin definir.

## 5. Aparcamientos, garajes y estacionamientos

Papel: tipología. Subgrupos: garaje de vivienda, aparcamiento público, aparcamiento de centro comercial y estacionamiento con recarga.

ITC a evaluar: ITC-BT-28 si el uso es de pública concurrencia, ITC-BT-29 si hay riesgo de incendio, ITC-BT-52 si hay recarga.

Patrón de expediente: sin proyectos de referencia. El garaje vinculado a viviendas no hereda el índice de la familia 3.

## 6. Alumbrado

Papel: sistema, que puede ir dentro de otra tipología. Subgrupos: alumbrado exterior (vial, ornamental, deportivo, túnel) e interior (comercial, industrial, emergencia).

ITC a evaluar: ITC-BT-09 en exterior, ITC-BT-44 en receptores de alumbrado, ITC-BT-28 si el local es de pública concurrencia.

Patrón de expediente: sin proyectos de referencia. El anejo lumínico de la familia 3 no es un patrón de alumbrado exterior.

## 7. Recarga de vehículos eléctricos

Papel: sistema. Subgrupos: punto vinculado a vivienda, punto en aparcamiento, estación de recarga.

ITC a evaluar: ITC-BT-52. Esquema de la instalación y modo de carga se deciden con el expediente, no con esta ficha.

Patrón de expediente: sin proyectos de referencia.

## 8. Generación y autoconsumo

Papel: sistema. Subgrupos: fotovoltaica (conectada, aislada, con acumulación) y otras tecnologías (grupos, cogeneración, eólica de pequeña potencia).

ITC a evaluar: ITC-BT-40. El autoconsumo tiene además reglamentación sectorial que no está en el REBT ingerido.

Patrón de expediente: sin proyectos de referencia.

## 9. Suministro de seguridad y continuidad

Papel: sistema. Subgrupos: alumbrado de emergencia, grupo electrógeno, SAI, suministro complementario.

ITC a evaluar: ITC-BT-28 cuando el local sea de pública concurrencia. En los seis proyectos de referencia solo está justificada la autonomía de una hora del alumbrado de emergencia. No hay patrón de grupo ni de SAI.

Patrón de expediente: sin proyectos de referencia para el suministro complementario.

## 10. Centros de datos e infraestructuras críticas

Papel: tipología. Condiciones habituales a registrar: continuidad, climatización, baterías y muy baja tensión. No se declaran por el nombre del local.

ITC a evaluar: ITC-BT-28 si hay pública concurrencia, ITC-BT-30 si el local tiene características especiales, ITC-BT-36 en muy baja tensión.

Patrón de expediente: sin proyectos de referencia.

## 11. Sanitaria y médica

Papel: tipología. Un consultorio puede ser solo comercial, o también de pública concurrencia si la ocupación supera 50 personas. Un quirófano añade la ITC-BT-38 y no se modela como un local de pública concurrencia más.

ITC a evaluar: ITC-BT-28 si entra por ocupación o por el uso listado; ITC-BT-38 en quirófanos y salas de intervención.

Patrón de expediente: sin proyectos de referencia. El centro de audífonos de la familia 3 es un comercio, no un local de uso médico de la ITC-BT-38.

## 12. Agrícola, ganadera y rural

Papel: tipología. Subgrupos: nave agrícola, invernadero, granja, riego, bombeo.

ITC a evaluar: ITC-BT-35. ITC-BT-33 si la instalación es provisional.

Patrón de expediente: sin proyectos de referencia.

## 13. Temporales, ferias y obras

Papel: tipología. Subgrupos: instalación provisional de obra, feria, stand, caseta, evento temporal.

ITC a evaluar: ITC-BT-33 en obras e instalaciones provisionales, ITC-BT-34 en ferias y stands. Un recinto de espectáculos fijo sigue en la familia 3.

Patrón de expediente: sin proyectos de referencia.

## 14. Emplazamientos y locales de características especiales

Papel: condición que se añade a una tipología, no un sustituto de ella. Puede aparecer en vivienda, comercio, industria o pública concurrencia.

Condiciones a registrar, cada una con su ITC orientativa: bañera o ducha (ITC-BT-27), incendio o explosión (ITC-BT-29), local húmedo, mojado, corrosivo, polvoriento o de temperatura extrema (ITC-BT-30), piscinas y fuentes (ITC-BT-31), elevación y transporte (ITC-BT-32), muy baja tensión (ITC-BT-36), tensiones especiales (ITC-BT-37), quirófano (ITC-BT-38), cercas (ITC-BT-39), caravanas (ITC-BT-41), puertos y marinas (ITC-BT-42), muebles (ITC-BT-49), sauna (ITC-BT-50).

Patrón de expediente: sin proyectos de referencia. Los seis locales de pública concurrencia no documentan ninguna de estas condiciones como patrón reutilizable.

## 15. Automatización, control y gestión técnica

Papel: sistema. Subgrupos: domótica, inmótica, control de alumbrado y clima, supervisión de cuadros.

ITC a evaluar: ITC-BT-51 en viviendas y edificios. Automatización industrial y ciberseguridad quedan fuera de esa ITC y sin patrón.

Patrón de expediente: sin proyectos de referencia.

## 16. Alta tensión, centros de transformación y líneas

Papel: familia normativa distinta. Cuando la instalación trabaja en alta tensión queda fuera del ámbito ordinario del REBT. Subgrupos: centro de transformación, subestación, línea de alta tensión, línea de distribución en baja tensión de compañía.

Referencias a evaluar fuera de este índice: RAT y LAT, según el caso. Las redes de distribución del REBT (ITC-BT-06, 07 y 11) no se cubren con el patrón de un local receptor.

Patrón de expediente: sin proyectos de referencia. Ixentia no redacta esta familia con la plantilla de pública concurrencia.

## 17. Otras infraestructuras y servicios

Papel: tipología residual (infraestructura urbana, bombeo, telecomunicaciones de obra civil y servicios que no encajan en las familias 1 a 16). Cada caso trae reglamentación sectorial propia.

Patrón de expediente: sin proyectos de referencia. No se usa como cajón del local que todavía no está clasificado: si el uso es de pública concurrencia, el patrón es el de la familia 3.
