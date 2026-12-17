# En qué consiste Ixentia Engineering

Ixentia Engineering es el centro de control de un proyecto eléctrico de baja tensión. Reúne en una sola aplicación el expediente (cuadros, circuitos, equipos, planos, presupuesto, requisitos e incidencias) y una jerarquía de agentes de IA que revisan ese expediente por departamentos. El agente propone un trabajo y cambios concretos sobre el expediente; una persona los acepta, los verifica o los rechaza. El proyecto solo queda válido cuando esa persona ha dado por bueno el trabajo de los doce agentes, en orden.

La idea es la de un editor de código con IA, pero para ingenieros eléctricos: el expediente es el «código», los agentes proponen cambios como un diff y el ingeniero decide qué entra.

Se abre en el navegador en `https://localhost`. La dirección no cambia al moverse por las pantallas: la sesión vive en una cookie y la sección abierta vive en el navegador. Al recargar, la aplicación comprueba la sesión y entra de nuevo si la cookie sigue vigente.

Las credenciales de este equipo no van en este documento. Están en `.env`.

## Para qué sirve

Un expediente de baja tensión pasa por varias manos: quien saca los requisitos, quien revisa la normativa, quien diseña cuadros y circuitos, quien calcula, quien dibuja el unifilar, quien elige los equipos, quien mide, quien presupuesta, quien junta la documentación y quien da el visto bueno. La aplicación pone cada una de esas manos en un departamento, con su agente, y obliga a que el trabajo se revise antes de dar el proyecto por cerrado.

Con los datos de demostración hay dos expedientes inventados:

- **BT-2407**, cuadro general de oficinas Norte.
- **BT-2418**, reforma de un local comercial en Chamberí.

Sirven para recorrer la interfaz. No describen una instalación real.

## Cómo se usa

La barra lateral tiene cuatro grupos. Se pliega a una columna de iconos.

**General**

- **Command Center.** El resumen de toda la cartera: cuántos proyectos hay, cuántos están validados por los doce agentes, cuántos trabajos esperan a una persona, las tareas de agentes en curso, los cambios propuestos sin decidir, la trazabilidad de requisitos, la potencia instalada, la actividad reciente de los agentes, el riesgo, el presupuesto, las incidencias y las alertas.
- **Proyectos.** Las tarjetas del workspace abierto. Al abrir una, la primera pestaña es la cadena de partes. Las demás enseñan el unifilar, una vista 3D, los equipos, el presupuesto, la calidad y los documentos. Crear un proyecto abre un workspace nuevo, aislado del resto, y deja el expediente vacío en el asistente.
- **Workspace IA.** Dos zonas a la altura de la pantalla, como un editor. A la izquierda, el expediente en `proyecto.md`, en vista previa, y se reescribe cuando cambian los datos. A la derecha, el asistente: el modelo se elige al pie del cuadro de texto. La barra se pliega y deja solo los iconos. En un expediente sin circuitos el asistente pide las premisas de pública concurrencia; cuando están, crea el cuadro y los circuitos dichos y lanza a los doce agentes. Las premisas de las demás familias de instalación no están escritas. Tareas, cambios, ficheros y normativa se consultan en los departamentos.

**Expediente**

Siete partes, las del proyecto de pública concurrencia: memoria, normativa, cálculos, alumbrado, planos, presupuesto y revisión. Cada una enseña el resumen de lo que han hecho sus especialistas, el historial de ese proyecto y lo que ha ido cambiando. No hay un cuadro para hablar con el agente: la conversación está solo en el Workspace. El punto de color es el estado de esa parte.

| Parte | Qué se ve |
| --- | --- |
| Memoria | Datos del encargo y descripción. El estudio de seguridad y salud y el pliego no se redactan |
| Normativa | Citas del agente. Una cita no declara cumplimiento |
| Cálculos | Cuadro, circuitos, secciones y protecciones propuestas |
| Alumbrado | Circuitos de alumbrado y emergencia. Sin estudio lumínico ni VEEI |
| Planos | Unifilar. Sin planos de planta |
| Presupuesto | Mediciones y partidas |
| Revisión | Incoherencias, cambios y dictamen |

Los especialistas siguen siendo doce. Cada parte enseña su trozo de `proyecto.md`, el asistente para pedir cambios y un botón para aceptar ese trabajo. Una persona con permiso lo acepta; el modelo no escribe el expediente.

**Supervisión**

- **Agentes IA.** Solo se mira. Los agentes son las siete partes del expediente: memoria, normativa, cálculos, alumbrado, planos, presupuesto y revisión. Muestra el grafo, la tabla por proyecto y el historial. Desde esa pantalla no se lanza ni se acepta nada.

**Perfil**

Nombre, usuario y contraseña. También se crea un workspace y se le cambia el nombre. Abrir un workspace deja la sesión en ese espacio.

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

- Los agentes no cambian el expediente por su cuenta. Proponen un cambio (por ejemplo, subir la sección de C3 de 4 a 6 mm²) y solo un administrador o un revisor puede aceptarlo. Si el expediente cambió mientras tanto, la propuesta queda sustituida y no se aplica. El cuadro y los circuitos iniciales de un expediente vacío salen de las premisas que ha escrito la persona, sin sección ni protección.
- Aceptar un cambio sube la versión del expediente, deja constancia de quién lo propuso y quién lo aceptó, y marca para repetir los departamentos que dependían de ese dato.

El proyecto es válido cuando los doce están verificados. Verificar al ingeniero jefe es el último paso. Esa validación es interna: no firma el proyecto ante un organismo ni sustituye el cálculo de un ingeniero.

## Qué hacen los agentes

Cada agente calcula con reglas fijas sobre el expediente, sin un modelo de lenguaje: intensidad de empleo, caída de tensión con los límites de la ITC-BT-19, protección y sección mínimas, mediciones y presupuesto. El agente de normativa busca en el REBT y cita la ITC, el apartado y la página, y separa lo obligatorio de lo recomendado. QA busca contradicciones, como una protección mayor de lo que aguanta el cable. El ingeniero jefe redacta un dictamen preliminar con lo que falta.

También generan ficheros: entrada para Caneco, unifilar en DXF, mediciones en CSV, presupuesto BC3, exportación a Menfis y borrador de memoria técnica.

La base de conocimiento de baja tensión está en `knowledge/`: criterios de cálculo con su origen (REBT, norma UNE o práctica), plantilla de memoria y checklist de expediente. El patrón relleno es el de pública concurrencia, sacado de seis proyectos reales (cuatro de restauración, que lo son siempre, y dos comercios —una óptica y un centro de audífonos— que también lo son porque la ocupación del REBT supera las 50 personas). Las premisas para empezar un expediente son las de esa familia y cambiarán con el tipo de instalación. El resto de familias está solo estructurado y no tiene lista de premisas. En local están el índice del REBT y las fichas anonimizadas de esos proyectos. De ellos se ha sacado, por ejemplo, que los bares y restaurantes siempre son de pública concurrencia (ITC-BT-28) y que esos proyectos justifican la caída de tensión total desde el origen, con 4 % en alumbrado y 6 % en fuerza.

## De qué está hecha

Es un sistema de microservicios. El navegador solo habla con Nginx (puertos 80 y 443). Nginx reparte cada ruta al servicio que corresponde, por una red interna con TLS mutuo. Cada servicio tiene su propia base de datos y comprueba el token de sesión aunque la llamada llegue de dentro.

| Pieza | Qué guarda o qué hace |
| --- | --- |
| identity-service | Usuarios, sesión y tokens |
| project-service | Proyectos, cuadros, circuitos, equipos y entregables; el modelo del expediente con su versión y su historial de cambios |
| engineering-service | Cálculos y planos registrados |
| budget-service | Partidas de presupuesto |
| quality-service | Requisitos, incidencias y cambios de revisión |
| agent-service | Los doce agentes, el orquestador, las propuestas de cambio, los ficheros generados, la búsqueda normativa, la validación humana y Knowledge Studio (agentes, skills, versiones y, si hay clave, la prueba con el modelo) |
| document-service | Documentos del proyecto y la biblioteca de conocimiento de la organización |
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
- `docs/knowledge-studio.md`, `docs/agent-management.md`, `docs/agent-skills.md`, `docs/document-ingestion.md`, `docs/knowledge-rag.md` y `docs/knowledge-security.md`: Knowledge Studio, agentes, skills, biblioteca, búsqueda y límites del modelo.
- `docs/arquitectura.md` y `docs/estructura-del-repositorio.md`: servicios y carpetas.
- `docs/frontend.md`: pantallas y estilos.
- `docs/ciberseguridad.md`: controles aplicados. La norma es `SECURITY_GUIDELINES.md`.
- `docs/datos-de-demostracion.md`: las semillas BT-2407 y BT-2418.
- `docs/product/PLAN_MAESTRO.md`: la especificación de producto.

`PANTALLAS.md`, si está en esta misma carpeta, recorre cada pantalla una por una. Es una nota local y no forma parte del repositorio.
