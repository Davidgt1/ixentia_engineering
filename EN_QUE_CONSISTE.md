# En qué consiste Ixentia Engineering

Ixentia Engineering es el centro de control de un proyecto eléctrico de baja tensión. Reúne en una sola aplicación el expediente (cuadros, circuitos, equipos, planos, presupuesto, requisitos e incidencias) y una jerarquía de agentes de IA que revisan ese expediente por departamentos. El agente propone un trabajo y cambios concretos sobre el expediente; una persona los acepta, los verifica o los rechaza. El proyecto solo queda válido cuando esa persona ha dado por bueno el trabajo de los doce agentes, en orden.

La idea es la de un editor de código con IA, pero para ingenieros eléctricos: el expediente es el «código», los agentes proponen cambios como un diff y el ingeniero decide qué entra.

Se abre en el navegador en `https://localhost`. La dirección no cambia al moverse por las pantallas: la sesión vive en una cookie y la sección abierta vive en el navegador. Si se recarga la página, hay que volver a entrar.

Las credenciales de este equipo no van en este documento. Están en `.env`.

## Para qué sirve

Un expediente de baja tensión pasa por varias manos: quien saca los requisitos, quien revisa la normativa, quien diseña cuadros y circuitos, quien calcula, quien dibuja el unifilar, quien elige los equipos, quien mide, quien presupuesta, quien junta la documentación y quien da el visto bueno. La aplicación pone cada una de esas manos en un departamento, con su agente, y obliga a que el trabajo se revise antes de dar el proyecto por cerrado.

Con los datos de demostración hay dos expedientes inventados:

- **BT-2407**, cuadro general de oficinas Norte.
- **BT-2418**, reforma de un local comercial en Chamberí.

Sirven para recorrer la interfaz. No describen una instalación real.

## Cómo se usa

La barra lateral tiene tres grupos.

**General**

- **Command Center.** El resumen de toda la cartera: cuántos proyectos hay, cuántos están validados por los doce agentes, cuántos trabajos esperan a una persona, las tareas de agentes en curso, los cambios propuestos sin decidir, la trazabilidad de requisitos, la potencia instalada, la actividad reciente de los agentes, el riesgo, el presupuesto, las incidencias y las alertas.
- **Proyectos.** Una tarjeta por expediente, con el avance de validación (por ejemplo 5/12). Al abrirla, la primera pestaña es la cadena de departamentos. Las demás enseñan el unifilar, una vista 3D, los equipos, el presupuesto, la calidad y los documentos.
- **Workspace IA.** La mesa de trabajo con el orquestador, en tres zonas. A la izquierda, el expediente: cuadros y circuitos con su sección y protección, la versión del modelo y los ficheros generados. En el centro, las tareas de cada agente (al pulsar una se ve su razonamiento resumido, hallazgos, citas y ficheros), los cambios propuestos con el antes y el después, el visor de ficheros y el buscador de normativa. A la derecha, la conversación con el orquestador: se le pide, por ejemplo, «Prepara el expediente completo» y reparte el trabajo entre los agentes.

**Departamentos**

Doce pestañas, una por agente. El punto de color junto a cada nombre es el estado de ese agente en el proyecto activo.

| Fase | Departamento | De qué depende |
| --- | --- | --- |
| 1 Definición | Requisitos | De nada |
| 1 Definición | Normativa | De nada |
| 2 Diseño | Diseño eléctrico | De Requisitos y de Normativa |
| 2 Diseño | Cálculo eléctrico | De Diseño eléctrico |
| 2 Diseño | CAD unifilar | De Cálculo eléctrico |
| 2 Diseño | Equipos | De Cálculo eléctrico |
| 3 Cuantificación | Mediciones | De CAD unifilar y de Equipos |
| 3 Cuantificación | Presupuesto | De Mediciones |
| 4 Entrega | Documentación | De CAD unifilar y de Presupuesto |
| 5 Control | QA técnico | De Documentación |
| 5 Control | Impacto de revisión | De Documentación |
| 6 Dirección | Ingeniero jefe | De QA técnico y de Impacto de revisión |

En cada departamento se ve el trabajo de esa especialidad (la matriz de requisitos, el esquema, las longitudes, las partidas, los entregables, las incidencias, los cambios de revisión o el dictamen) y, a la derecha, el panel del agente: la instrucción, el botón de ejecutarlo, el último resultado y los botones **Verificar** y **Rechazar**.

**Supervisión**

- **Agentes IA.** No ejecuta agentes. Muestra el estado: un diagrama de la jerarquía, una tabla de proyectos por departamento y el historial de trabajos con el comentario de quien revisó. Pulsar un nodo o una celda abre ese departamento en ese proyecto.

## Qué decide la persona y qué decide el programa

El agente no se aprueba a sí mismo. Los estados de un departamento en un proyecto son estos:

| En pantalla | Qué significa |
| --- | --- |
| Sin ejecutar | Ese agente todavía no ha trabajado en el proyecto |
| Por verificar | Hay un trabajo nuevo esperando a una persona |
| Verificado | Una persona lo ha dado por bueno |
| Rechazado | Una persona lo ha rechazado; hay que repetirlo |
| Repetir | Estaba verificado, pero un departamento anterior ha cambiado |

Reglas que aplica el servidor, no solo la pantalla:

- Ejecutar un agente deja ese departamento por verificar.
- Si se repite o se rechaza un departamento, los posteriores que ya estaban verificados pasan a repetir, porque se apoyaban en algo que ha cambiado.
- No se puede verificar un departamento si los anteriores de los que depende no están verificados.
- Verificar y rechazar solo pueden hacerlo un administrador o un revisor. Un ingeniero puede lanzar el agente, pero no decidir.

- Los agentes no cambian el expediente por su cuenta. Proponen un cambio (por ejemplo, subir la sección de C3 de 4 a 6 mm²) y solo un administrador o un revisor puede aceptarlo. Si el expediente cambió mientras tanto, la propuesta queda sustituida y no se aplica.
- Aceptar un cambio sube la versión del expediente, deja constancia de quién lo propuso y quién lo aceptó, y marca para repetir los departamentos que dependían de ese dato.

El proyecto es válido cuando los doce están verificados. Verificar al ingeniero jefe es el último paso. Esa validación es interna: no firma el proyecto ante un organismo ni sustituye el cálculo de un ingeniero.

## Qué hacen los agentes

Cada agente calcula con reglas fijas sobre el expediente, sin un modelo de lenguaje: intensidad de empleo, caída de tensión con los límites de la ITC-BT-19, protección y sección mínimas, mediciones y presupuesto. El agente de normativa busca en el REBT y cita la ITC, el apartado y la página, y separa lo obligatorio de lo recomendado. QA busca contradicciones, como una protección mayor de lo que aguanta el cable. El ingeniero jefe redacta un dictamen preliminar con lo que falta.

También generan ficheros: entrada para Caneco, unifilar en DXF, mediciones en CSV, presupuesto BC3, exportación a Menfis y borrador de memoria técnica.

La base de conocimiento de baja tensión está en `knowledge/`: criterios de cálculo, plantilla de memoria, checklist de expediente y, en local, el índice del REBT y fichas de los proyectos tipo.

## De qué está hecha

Es un sistema de microservicios. El navegador solo habla con Nginx (puertos 80 y 443). Nginx reparte cada ruta al servicio que corresponde, por una red interna con TLS mutuo. Cada servicio tiene su propia base de datos y comprueba el token de sesión aunque la llamada llegue de dentro.

| Pieza | Qué guarda o qué hace |
| --- | --- |
| identity-service | Usuarios, sesión y tokens |
| project-service | Proyectos, cuadros, circuitos, equipos y entregables; el modelo del expediente con su versión y su historial de cambios |
| document-service | Documentos subidos |
| engineering-service | Cálculos y planos registrados |
| budget-service | Partidas de presupuesto |
| quality-service | Requisitos, incidencias y cambios de revisión |
| agent-service | Los doce agentes, el orquestador, las propuestas de cambio, los ficheros generados, la búsqueda normativa y la validación humana |
| integration-service | Llamadas a los conectores de fabricante |
| audit-service | Auditoría |
| notification-service | Avisos |
| mock-vendor-service | Respuestas simuladas de Caneco, ZWCAD y Menfis GO. No tiene dirección pública |

La interfaz es una aplicación React. El aspecto es un centro de mando oscuro: fondo `#07111F`, paneles `#102238`, azul eléctrico `#00A8FF`, cian para la IA, verde para lo verificado y ámbar para lo que espera revisión.

La identidad de quien entra sale del token, nunca de un campo del formulario de las peticiones posteriores. Las cookies de sesión no las puede leer el JavaScript de la página.

## Qué es de verdad y qué está simulado

Guardado de verdad, y leído por las pantallas: proyectos, circuitos, equipos, requisitos, incidencias, partidas, documentos subidos, trabajos de los agentes, cambios propuestos y aceptados, ficheros generados y la decisión de quien los revisó.

Calculado de verdad, pero preliminar: intensidades, caídas de tensión, secciones y protecciones de los agentes. La intensidad admisible del cable es orientativa (un solo método de instalación) y no hay cortocircuito ni selectividad. Es un borrador para el ingeniero, no un cálculo firmado.

Simulado en esta versión:

- Caneco BT, ZWCAD/AutoCAD y Menfis GO. Los ficheros que los sustituyen llevan «mock» en el nombre y en el contenido, y el visor lo avisa. El DWG es un marcador, no un fichero de AutoCAD. El DXF sí es un dibujo real generado por Ixentia.
- Los precios del presupuesto.
- La respuesta de «Ejecutar agente» por el camino antiguo, mientras no haya una clave de proveedor de lenguaje.
- La vista 3D. La altura de cada aparato sigue la potencia del circuito. No es un modelo BIM.
- El riesgo de las tarjetas. Lo calcula la pantalla a partir de la gravedad de las incidencias abiertas.

## Dónde está el detalle

Este archivo es la explicación general. El resto está en `docs/`:

- `docs/estado-actual.md`: qué está construido ahora.
- `docs/agentes-y-validacion.md`: la jerarquía, los estados y la API de verificación.
- `docs/workspace-ia.md`: orquestador, propuestas de cambio, ficheros y normativa.
- `docs/arquitectura.md` y `docs/estructura-del-repositorio.md`: servicios y carpetas.
- `docs/frontend.md`: pantallas y estilos.
- `docs/ciberseguridad.md`: controles aplicados. La norma es `SECURITY_GUIDELINES.md`.
- `docs/datos-de-demostracion.md`: las semillas BT-2407 y BT-2418.
- `docs/product/PLAN_MAESTRO.md`: la especificación de producto.

`PANTALLAS.md`, si está en esta misma carpeta, recorre cada pantalla una por una. Es una nota local y no forma parte del repositorio.
