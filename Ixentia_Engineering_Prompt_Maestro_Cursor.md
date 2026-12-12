# Ixentia Engineering — Prompt maestro para Cursor
## Evolución hacia un entorno de ingeniería eléctrica asistida por IA

> **Objetivo:** evolucionar la aplicación existente de Ixentia Engineering hacia una experiencia equivalente a Cursor para ingeniería eléctrica: el usuario describe objetivos en lenguaje natural, un equipo de agentes especializados desarrolla el expediente sobre un modelo de proyecto compartido, utiliza herramientas profesionales mediante conectores y propone cambios revisables. Ningún agente puede aprobar su propio trabajo ni sustituir la responsabilidad del ingeniero competente.

---

# PARTE I. PROMPT PARA CURSOR

Copia desde **«PROMPT DE IMPLEMENTACIÓN»** hasta el final de la Parte I y pégalo en Cursor, con el repositorio actual de Ixentia Engineering abierto.

---

# PROMPT DE IMPLEMENTACIÓN

Actúa como arquitecto principal de software, ingeniero de IA multiagente y responsable técnico de producto. Vas a evolucionar el proyecto existente **Ixentia Engineering**. No construyas una aplicación nueva ni sustituyas la arquitectura actual sin justificarlo. Primero inspecciona el repositorio, los servicios, las bases de datos, las APIs, las pantallas, los modelos, los tests y los documentos existentes. Después plantea y ejecuta la evolución de forma incremental, compatible con lo que ya funciona.

## 1. Visión de producto

Ixentia Engineering debe convertirse en un **entorno de desarrollo de proyectos eléctricos de baja tensión asistido por IA**, inspirado en la experiencia de Cursor para programadores.

El usuario podrá:

1. Crear un proyecto eléctrico y describirlo en lenguaje natural.
2. Adjuntar planos, PDFs, memorias, hojas Excel, presupuestos, fichas técnicas y documentación del cliente.
3. Conversar con un agente coordinador que traduzca la petición en un plan de trabajo.
4. Ver cómo los agentes especialistas trabajan sobre el mismo expediente.
5. Revisar propuestas de cambios antes de incorporarlas al proyecto.
6. Aceptar, rechazar o pedir modificaciones de cada propuesta.
7. Abrir la ventana de un agente para revisar su razonamiento técnico resumido, fuentes, resultados, ficheros y tareas.
8. Ver en una ventana centralizada el avance global, las dependencias, los bloqueos y los cambios pendientes.
9. Ejecutar conectores con Caneco BT, CAD y herramientas de mediciones/presupuestos.
10. Obtener un expediente técnico trazable, coherente y preparado para la revisión final de un ingeniero competente.

La IA **no debe modificar silenciosamente el proyecto aprobado**. Todo cambio propuesto debe generar una operación revisable, con diferencias, motivo, agente, evidencias, impacto y estado.

## 2. Estado actual que debes preservar

La aplicación ya dispone de:

- Frontend React y una interfaz oscura tipo centro de mando.
- Acceso mediante `https://localhost`, Nginx y sesión mediante cookie.
- Microservicios separados:
  - `identity-service`
  - `project-service`
  - `document-service`
  - `engineering-service`
  - `budget-service`
  - `quality-service`
  - `agent-service`
  - `integration-service`
  - `audit-service`
  - `notification-service`
  - `mock-vendor-service`
- Datos de demostración BT-2407 y BT-2418.
- Nueve departamentos actuales:
  1. Requisitos
  2. Cálculo eléctrico
  3. CAD unifilar
  4. Mediciones
  5. Presupuesto
  6. Documentación
  7. QA técnico
  8. Impacto de revisión
  9. Ingeniero jefe
- Estados de trabajo: sin ejecutar, por verificar, verificado, rechazado y repetir.
- Separación entre quien ejecuta un agente y quien verifica su trabajo.
- Auditoría y reglas de invalidación de departamentos posteriores cuando cambia un trabajo anterior.
- Conectores simulados para Caneco, ZWCAD y Menfis GO.
- Una vista central de supervisión de agentes.

**No rompas el flujo actual de nueve validaciones.** Evoluciónalo para soportar agentes adicionales, subtareas, ejecuciones paralelas y aprobaciones por cambio. Mantén compatibilidad con los expedientes de demostración y las APIs existentes siempre que sea razonable.

Antes de tocar código:
- Inspecciona `docs/estado-actual.md`, `docs/agentes-y-validacion.md`, `docs/arquitectura.md`, `docs/estructura-del-repositorio.md`, `docs/frontend.md`, `docs/ciberseguridad.md`, `docs/datos-de-demostracion.md` y `docs/product/PLAN_MAESTRO.md`.
- Comprueba `SECURITY_GUIDELINES.md`.
- Identifica los contratos API y modelos reales; no asumas que este documento describe todos los detalles.
- Presenta un diagnóstico de lo existente, una propuesta de cambios y un plan por fases.
- No elimines funcionalidades existentes para simplificar la implementación.

## 3. Arquitectura funcional: orquestador + 12 agentes especialistas

Implementa **12 agentes especialistas** y un **orquestador central**. El orquestador es un componente de coordinación, no un decimotercer especialista ni un sustituto del ingeniero jefe.

Los agentes no son doce chatbots aislados. Cada uno tendrá:
- Una misión y límites explícitos.
- Instrucciones de sistema versionadas.
- Herramientas autorizadas.
- Entradas y salidas estructuradas.
- Fuentes documentales permitidas.
- Criterios de aceptación.
- Capacidad de crear propuestas de cambio, no de aprobarlas.
- Memoria de trabajo limitada al proyecto y a la tarea.
- Registro de ejecución, coste, duración, errores y evidencias.
- Capacidad de solicitar aclaraciones o delegar subtareas al orquestador.
- Prohibición de inventar resultados de software externo o declarar un cálculo válido sin evidencia.

### Agente 1 — Requisitos y alcance

**Misión:** transformar la petición del usuario y los documentos iniciales en requisitos verificables.

Responsabilidades:
- Identificar uso del edificio, actividad, superficies, ocupación, suministros, tensiones, potencias, simultaneidad y condiciones de servicio.
- Extraer requisitos del cliente y distinguirlos de hipótesis.
- Detectar información ausente, ambigua o contradictoria.
- Crear una matriz de requisitos con identificador único, descripción, origen, prioridad, estado y criterio de comprobación.
- Formular preguntas al usuario cuando falten datos esenciales.

Entregables:
- `requirements.json`
- Matriz de requisitos.
- Lista de hipótesis y preguntas pendientes.
- Trazabilidad requisito → circuito/equipo/plano/documento → verificación.

No debe inventar valores de diseño para rellenar huecos. Las hipótesis deben aparecer claramente etiquetadas y necesitar aprobación cuando afecten a la seguridad o al dimensionamiento.

### Agente 2 — Experto en normativa y reglamentación

**Misión:** localizar, interpretar y aplicar requisitos normativos relevantes para el proyecto.

Conocimientos a gestionar:
- REBT: Real Decreto 842/2002 e Instrucciones Técnicas Complementarias aplicables.
- Guías técnicas oficiales de aplicación del REBT, identificadas como guías y no como sustituto del texto reglamentario.
- CTE y documentos básicos que correspondan al alcance.
- RITE cuando el proyecto incluya instalaciones térmicas dentro de su ámbito.
- Normativa de seguridad contra incendios, accesibilidad, prevención y otras disposiciones cuando sean pertinentes.
- Normas UNE/EN aplicables, teniendo en cuenta que algunas están sujetas a licencia y derechos de acceso.
- Reglamentación autonómica y municipal que resulte aplicable.
- Pliegos, requisitos del cliente y especificaciones particulares de la compañía distribuidora, diferenciándolos de la legislación.

Funciones:
- Identificar normativa aplicable según ubicación, uso, fecha, alcance y características de la instalación.
- Consultar una base documental versionada y con referencias exactas.
- Recuperar artículos, ITC, apartados y tablas relevantes.
- Citar siempre documento, edición/fecha, apartado y página cuando esté disponible.
- Diferenciar obligación legal, norma técnica, guía, recomendación y criterio interno.
- Detectar modificaciones normativas y evaluar su impacto sobre proyectos en curso.
- Generar una matriz de cumplimiento requisito normativo → evidencia del proyecto.
- Marcar como “requiere revisión humana” los casos ambiguos, interpretativos o de alto impacto.

**Regla crítica:** el agente no debe responder basándose únicamente en conocimiento paramétrico del modelo. Debe recuperar la fuente documental vigente y aportar citas verificables. Si no encuentra una fuente fiable, debe reconocerlo.

### Agente 3 — Diseño y arquitectura eléctrica

**Misión:** convertir los requisitos aprobados en una propuesta de arquitectura de la instalación.

Responsabilidades:
- Proponer distribución de cuadros, subcuadros, líneas y circuitos.
- Organizar cargas por zonas, usos y servicios.
- Proponer una estructura inicial de circuitos y cuadros.
- Definir criterios de diseño y documentar hipótesis.
- Coordinarse con normativa y cálculo antes de cerrar decisiones.
- Detectar incoherencias entre potencia, uso, distribución y requisitos.

Entregables:
- Árbol de cuadros y circuitos.
- Modelo preliminar de cargas.
- Diagrama lógico de distribución.
- Decisiones de diseño justificadas y pendientes.

No debe presentar una propuesta preliminar como diseño calculado o aprobado.

### Agente 4 — Cálculo eléctrico / Caneco

**Misión:** preparar, ejecutar y revisar los cálculos eléctricos mediante un conector verificable con Caneco BT u otra herramienta autorizada.

Responsabilidades:
- Preparar datos de entrada a partir del modelo de proyecto.
- Mapear cuadros, circuitos, cargas, longitudes, materiales, métodos de instalación y protecciones a los campos que admita el software.
- Generar el fichero de intercambio compatible con la versión concreta de Caneco.
- Lanzar el proceso mediante el adaptador local autorizado.
- Recuperar resultados reales y asociarlos a la ejecución.
- Analizar caídas de tensión, intensidades, cortocircuitos, protecciones, selectividad y demás comprobaciones que soporte la herramienta y el alcance.
- Detectar errores, advertencias, datos incompletos y resultados fuera de criterio.
- Proponer cambios de sección, protección, topología u otros parámetros, siempre como propuestas revisables.
- Volver a ejecutar el cálculo cuando cambie una entrada relevante.

Entregables:
- Fichero de intercambio.
- Registro de versión de Caneco y parámetros utilizados.
- Resultado original exportado por el software.
- Informe de errores y advertencias.
- Resumen estructurado de comprobaciones.
- Propuestas de corrección.

**No simular cálculos reales.** Si el conector está en modo mock, la interfaz y el informe deben mostrarlo inequívocamente. Una estimación del navegador nunca se etiquetará como cálculo validado.

### Agente 5 — CAD y esquemas unifilares

**Misión:** generar y mantener planos eléctricos coherentes con el modelo de proyecto.

Responsabilidades:
- Crear esquemas unifilares a partir de cuadros, circuitos, protecciones y equipos.
- Mantener identificadores consistentes entre planos, mediciones, cálculos y memoria.
- Aplicar plantillas, cajetines, capas, bloques y convenciones del proyecto.
- Detectar elementos sin representación, duplicados o referencias rotas.
- Comparar revisiones de planos.
- Exportar e importar ficheros mediante el adaptador CAD disponible.

Entregables:
- Fichero de intercambio editable.
- Plano exportado.
- Registro de versión, capas, bloques y elementos.
- Informe de validación de referencias cruzadas.

**Compatibilidad DWG:** no presupongas que se puede generar DWG nativo sin una biblioteca o aplicación compatible y autorizada. Diseña el adaptador para usar el mecanismo disponible: API/automatización de AutoCAD, SDK/licencia correspondiente o un formato intermedio como DXF cuando sea apropiado. La conversión a DWG debe realizarse mediante una herramienta compatible instalada y autorizada. No cambies silenciosamente el formato solicitado.

### Agente 6 — Equipos y especificaciones técnicas

**Misión:** gestionar equipos, materiales y características técnicas de la instalación.

Responsabilidades:
- Proponer equipos adecuados al requisito y a los resultados de cálculo.
- Consultar catálogos y fichas técnicas de fabricantes disponibles legalmente.
- Extraer características técnicas: intensidades, curvas, poder de corte, dimensiones, referencias, certificaciones y compatibilidades.
- Comprobar que la selección coincide con las condiciones del circuito y las exigencias normativas.
- Gestionar alternativas y equivalencias sin asumir que dos referencias son idénticas.
- Mantener fabricante, referencia, fuente, fecha y versión de ficha.

Entregables:
- Lista de equipos y materiales.
- Fichas técnicas vinculadas.
- Comparativa de alternativas.
- Justificación de selección y advertencias.

### Agente 7 — Mediciones

**Misión:** obtener mediciones coherentes con planos y modelo eléctrico.

Responsabilidades:
- Extraer longitudes, unidades, cantidades y características de líneas, canalizaciones, cuadros y equipos.
- Relacionar cada medición con su origen: plano, circuito, equipo, documento o hipótesis.
- Detectar mediciones sin soporte y elementos no medidos.
- Comparar mediciones entre revisiones.
- Preparar exportaciones compatibles con el programa de mediciones.

Entregables:
- Estructura de capítulos y partidas medidas.
- Mediciones desglosadas.
- Trazabilidad de cada cantidad.
- Informe de diferencias y elementos pendientes.

No debe inventar longitudes a partir de un plano que no pueda interpretar con suficiente fiabilidad. En esos casos debe solicitar medición o revisión humana.

### Agente 8 — Presupuesto / Menfis GO

**Misión:** preparar el presupuesto a partir de mediciones, bases de precios y criterios económicos aprobados.

Responsabilidades:
- Organizar capítulos, partidas, unidades, descompuestos y mediciones.
- Consultar bases de precios autorizadas y versionadas.
- Generar o importar formatos compatibles, como BC3, cuando corresponda.
- Comparar presupuesto actual con revisiones anteriores.
- Detectar partidas sin precio, duplicadas o sin medición.
- Separar costes directos, indirectos, gastos generales, beneficio e impuestos según la configuración del proyecto.

Entregables:
- Presupuesto estructurado.
- Fichero de intercambio.
- Informe de partidas incompletas.
- Comparativa de revisiones.

El agente no debe afirmar que ha escrito en Menfis GO si únicamente ha generado un BC3 o un fichero intermedio.

### Agente 9 — Documentación y memoria técnica

**Misión:** generar los documentos técnicos del proyecto a partir de información aprobada y trazable.

Responsabilidades:
- Preparar memoria descriptiva y justificativa.
- Generar anexos de cálculo a partir de resultados reales.
- Incorporar relación de cuadros, circuitos, equipos, mediciones y presupuesto.
- Preparar pliegos, listados, índices y anexos que correspondan al alcance.
- Mantener referencias cruzadas y coherencia entre documentos.
- Generar documentos editables, preferentemente DOCX, y PDF de entrega.
- Identificar datos ausentes y no completar información crítica mediante invenciones.

Entregables:
- Memoria técnica.
- Anexos.
- Listados y tablas.
- Paquete documental versionado.
- Lista de comprobación de documentos requeridos.

### Agente 10 — QA técnico y cumplimiento

**Misión:** revisar de forma independiente la consistencia técnica y documental del expediente.

Responsabilidades:
- Comprobar requisitos, normativa, cálculos, planos, mediciones, presupuesto y memoria.
- Detectar contradicciones entre servicios y documentos.
- Verificar identificadores, potencias, secciones, protecciones, longitudes y referencias.
- Comprobar que los resultados citados proceden de herramientas y fuentes registradas.
- Crear incidencias con severidad, evidencia, responsable y criterio de cierre.
- Impedir que una comprobación no realizada se muestre como superada.

Entregables:
- Informe QA.
- Incidencias clasificadas.
- Matriz de comprobaciones.
- Dictamen técnico preliminar: conforme, no conforme o información insuficiente.

El agente QA debe tener independencia lógica: no debe limitarse a repetir el resultado del agente que produjo el entregable.

### Agente 11 — Impacto de revisión y control de cambios

**Misión:** determinar qué partes del proyecto quedan afectadas cuando cambia un dato, requisito, cálculo, equipo o plano.

Responsabilidades:
- Comparar versiones del expediente.
- Construir un grafo de dependencias entre requisitos, cargas, circuitos, cálculos, planos, mediciones, presupuesto y documentos.
- Identificar entregables potencialmente obsoletos.
- Solicitar la repetición de agentes afectados, no necesariamente de todos.
- Mostrar diferencias antes/después.
- Preparar un resumen de impacto para el usuario.

Entregables:
- Informe de impacto.
- Grafo de dependencias afectadas.
- Lista de tareas que deben repetirse.
- Comparación de revisiones.

### Agente 12 — Ingeniero jefe

**Misión:** coordinar la revisión final del expediente y emitir una recomendación de cierre para el ingeniero humano responsable.

Responsabilidades:
- Revisar los resultados de todos los departamentos.
- Comprobar que las dependencias están satisfechas.
- Resolver conflictos entre propuestas de agentes mediante nuevas tareas o solicitudes de aclaración.
- Detectar riesgos residuales y supuestos no confirmados.
- Comprobar que QA no mantiene incidencias bloqueantes.
- Preparar un resumen ejecutivo y un dictamen preliminar.
- Recomendar listo para revisión humana o no listo.

**Límite:** el agente Ingeniero jefe no firma, certifica ni legaliza el proyecto. La aprobación final y cualquier firma profesional corresponden a la persona competente.

## 4. Orquestador central

Implementa un servicio lógico de orquestación dentro de `agent-service` inicialmente, evitando crear otro microservicio hasta que exista una necesidad real de escalado.

El orquestador debe:
- Recibir la petición del usuario.
- Obtener el estado actual y la versión del expediente.
- Clasificar la intención: crear, consultar, modificar, calcular, dibujar, medir, presupuestar, documentar o revisar.
- Descomponer la petición en tareas.
- Elegir agentes y herramientas autorizadas.
- Construir el grafo de dependencias.
- Ejecutar en paralelo tareas independientes.
- Esperar a las dependencias necesarias.
- Consolidar resultados y conflictos.
- Crear propuestas de cambio.
- Solicitar aceptación humana cuando corresponda.
- Replanificar cuando el usuario rechace o modifique una propuesta.
- Mantener un registro completo de cada decisión y ejecución.

No permitas que los agentes se llamen entre sí de forma arbitraria o creen bucles de conversación ilimitados. Toda delegación debe pasar por el orquestador y tener:
- `task_id`
- `parent_task_id`
- `project_id`
- `agent_id`
- `input_refs`
- `expected_output_schema`
- `acceptance_criteria`
- `max_attempts`
- `timeout`
- `budget_limit`
- `status`

Establece límites de tokens, coste, duración, reintentos y profundidad de delegación. Si una tarea no puede completarse, debe quedar bloqueada con una explicación.

## 5. Cómo deben comunicarse los agentes

No utilices el historial de chat como fuente de verdad. Todos los agentes deben trabajar sobre un **Project Engineering Model (PEM)**, un modelo de datos estructurado y versionado del expediente.

El PEM debe representar, como mínimo:
- Proyecto y emplazamiento.
- Uso y características del edificio.
- Requisitos e hipótesis.
- Suministros y fuentes.
- Cuadros.
- Circuitos.
- Cargas y equipos.
- Conductores y canalizaciones.
- Protecciones.
- Cálculos y resultados externos.
- Planos y entidades CAD.
- Mediciones.
- Partidas y presupuesto.
- Documentos.
- Normativa aplicable.
- Incidencias.
- Revisiones y aprobaciones.

Cada entidad debe tener un identificador estable. Los nombres visibles pueden cambiar, pero las referencias internas no.

### Contrato común de salida de los agentes

Define modelos Pydantic para una respuesta normalizada, con campos equivalentes a:

```json
{
  "task_id": "uuid",
  "project_id": "uuid",
  "agent_id": "electrical_calculation",
  "status": "completed",
  "summary": "Resumen breve del trabajo",
  "findings": [],
  "proposed_changes": [],
  "evidence": [],
  "citations": [],
  "artifacts": [],
  "assumptions": [],
  "open_questions": [],
  "warnings": [],
  "blocking_issues": [],
  "downstream_impact": [],
  "requires_human_review": true
}
```

Adapta nombres y tipos a las convenciones del repositorio. No guardes este ejemplo como un JSON rígido si el proyecto ya tiene esquemas equivalentes.

### Propuestas de cambio

Cada cambio debe ser una operación tipada, no un texto libre. Ejemplos:
- Crear circuito.
- Modificar potencia.
- Cambiar sección.
- Cambiar protección.
- Crear cuadro.
- Añadir equipo.
- Actualizar medición.
- Modificar partida.
- Añadir apartado de memoria.
- Sustituir versión de plano.

Cada propuesta debe incluir:
- Valor anterior.
- Valor propuesto.
- Motivo.
- Agente y tarea que la originan.
- Evidencias y citas.
- Riesgo e impacto.
- Entregables afectados.
- Criterios de validación.
- Estado: propuesta, aceptada, rechazada, aplicada, fallida o sustituida.

La aceptación humana debe comprobar permisos, versión base y conflictos de concurrencia. Si el proyecto cambió desde que se generó la propuesta, no aplicar a ciegas: recalcular el diff y pedir revisión.

## 6. Experiencia de usuario: Cursor para ingenieros eléctricos

Conserva el lenguaje visual actual de Ixentia Engineering, pero evoluciona la navegación y las pantallas para que el flujo de trabajo se parezca a un IDE.

### 6.1 Engineering Workspace

Crear un espacio de trabajo de proyecto con tres zonas principales:

**A. Explorador del proyecto**
- Árbol de carpetas y entregables.
- Requisitos.
- Cuadros y circuitos.
- Cálculos.
- Planos.
- Equipos.
- Mediciones.
- Presupuesto.
- Memoria y documentos.
- Normativa.
- Incidencias y revisiones.

**B. Área de trabajo**
- Editor o visor según el tipo de archivo.
- Vista de tablas y entidades.
- Visor PDF.
- Visor de planos.
- Comparación de versiones.
- Vista de resultados de cálculo.
- Vista de presupuesto.

**C. Panel de IA**
- Chat con el orquestador.
- Tareas activas.
- Agentes trabajando.
- Propuestas de cambio.
- Evidencias y fuentes.
- Preguntas pendientes.

### 6.2 Ventana individual de cada agente

Cada agente tendrá su propia pantalla, conservando el acceso desde los nueve departamentos actuales y añadiendo los nuevos especialistas.

Debe mostrar:
- Estado y tarea actual.
- Objetivo e instrucciones.
- Datos de entrada.
- Fuentes documentales consultadas.
- Herramientas ejecutadas.
- Resultado y artefactos generados.
- Propuestas de cambio.
- Advertencias e incidencias.
- Dependencias y tareas bloqueadas.
- Historial de ejecuciones.
- Botones para aceptar, rechazar o pedir una nueva iteración, sujetos a permisos.

No muestres cadenas de pensamiento privadas del modelo. En su lugar, muestra un **resumen de trabajo auditable**: acciones realizadas, criterios utilizados, datos consultados, cálculos/herramientas ejecutados, evidencias, limitaciones y conclusión.

### 6.3 Command Center / vista centralizada

Evoluciona el Command Center hacia una vista de actividad en tiempo real:
- Grafo de agentes y dependencias.
- Línea temporal de tareas.
- Estado de cada agente.
- Tareas en cola, ejecución, bloqueo y revisión.
- Propuestas pendientes de aceptación.
- Incidencias y riesgos.
- Actividad reciente.
- Consumo y duración de ejecuciones.
- Progreso de entregables.
- Botón para pausar o cancelar una ejecución.
- Acceso directo al agente y a la evidencia que originó cada cambio.

La vista central no debe mostrar simplemente nueve o doce barras de progreso. Debe permitir comprender **qué está haciendo la IA, por qué lo hace, qué ha cambiado y qué necesita decidir el ingeniero**.

### 6.4 Panel de revisión de cambios

Inspírate en el flujo de revisión de Cursor:
- Mostrar diff antes/después.
- Aceptar o rechazar cada cambio.
- Aceptar o rechazar un conjunto de cambios relacionados.
- Solicitar una modificación mediante prompt.
- Ver qué agentes y entregables dependen del cambio.
- Deshacer una propuesta aplicada mediante una nueva revisión compensatoria, sin borrar auditoría.
- Mantener una bandeja de cambios pendientes.

No aplicar cambios directamente a documentos finales o modelos aprobados sin pasar por esta revisión.

## 7. Flujo de trabajo de un proyecto

Implementa un flujo que permita paralelismo controlado. La secuencia no debe ser una cadena rígida cuando las tareas no dependen entre sí.

### Fase 0 — Inicio y recopilación
1. Usuario crea el proyecto y describe el objetivo.
2. Sube archivos y documentación.
3. Agente de requisitos extrae información.
4. Agente de normativa identifica el marco aplicable.
5. Orquestador detecta huecos y pregunta al usuario.
6. El usuario confirma los datos esenciales.

### Fase 1 — Definición y arquitectura
1. Requisitos prepara la matriz.
2. Normativa prepara la matriz normativa inicial.
3. Diseño eléctrico propone cuadros, cargas y circuitos.
4. El usuario revisa las decisiones relevantes.
5. Se consolida una versión base del PEM.

### Fase 2 — Ingeniería y cálculo
1. Cálculo prepara el intercambio con Caneco.
2. El conector local ejecuta la herramienta real cuando esté disponible.
3. El agente analiza el resultado.
4. Equipos contrasta las selecciones con las condiciones de diseño.
5. Si hay errores, se generan propuestas.
6. El usuario acepta los cambios de diseño que correspondan.
7. Se repite el cálculo si cambian entradas relevantes.

### Fase 3 — Planos
1. CAD genera o actualiza el esquema.
2. Se comprueba correspondencia con el PEM y los resultados de cálculo.
3. El usuario revisa el plano.
4. Se registra la versión aceptada.

### Fase 4 — Mediciones y presupuesto
1. Mediciones extrae cantidades desde el modelo y los planos.
2. Presupuesto genera partidas y estructura económica.
3. El usuario revisa mediciones y presupuesto.
4. Se registran las versiones aprobadas.

### Fase 5 — Documentación
1. Documentación redacta memoria y anexos con datos aceptados.
2. Incorpora referencias y resultados reales.
3. QA comprueba coherencia.
4. El usuario revisa el paquete documental.

### Fase 6 — Revisión y cierre
1. QA ejecuta comprobaciones globales.
2. Impacto de revisión verifica que no haya entregables obsoletos.
3. Ingeniero jefe prepara el dictamen preliminar.
4. El ingeniero humano responsable revisa y decide.
5. Se congela una versión de entrega, con trazabilidad de aprobaciones.

### Ejecución en paralelo

Permite que normativa y requisitos trabajen a la vez; que equipos investigue catálogos mientras cálculo prepara datos, si no hay dependencia bloqueante; y que documentación prepare plantillas mientras se completan los cálculos. El orquestador debe respetar dependencias y distinguir resultados provisionales de aprobados.

## 8. Aprobación humana y estados

Conserva los estados existentes y amplíalos si hace falta:

- `not_started`
- `queued`
- `running`
- `waiting_for_input`
- `proposed`
- `pending_review`
- `verified`
- `rejected`
- `needs_rerun`
- `blocked`
- `failed`
- `cancelled`

Diferencia claramente:
- Estado de ejecución de una tarea.
- Estado de una propuesta de cambio.
- Estado de validación de un departamento.
- Estado global del proyecto.

Reglas:
- Un agente nunca se verifica a sí mismo.
- Un agente puede proponer, pero no aceptar su propuesta.
- Solo los roles autorizados pueden aprobar o rechazar.
- Un cambio aceptado invalida únicamente los resultados dependientes, según el grafo de impacto.
- Un cambio rechazado conserva el expediente y permite pedir otra propuesta.
- Un resultado mock no puede alcanzar estado de cálculo real verificado.
- La validación global requiere los controles obligatorios y aprobación humana.
- La aprobación interna de Ixentia no equivale a firma, visado, legalización ni certificación oficial.

## 9. Cómo leer y aprovechar grandes cantidades de normativa

Implementa un subsistema de conocimiento documental (RAG) separado lógicamente de los agentes. El agente normativo será su principal usuario, pero todos los agentes podrán consultar fuentes autorizadas según sus permisos.

### 9.1 Fuentes y jerarquía

Crea un registro de fuentes con:
- Organismo emisor.
- Título.
- Tipo de documento.
- Identificador oficial.
- URL o referencia de origen.
- Fecha de publicación.
- Fecha de entrada en vigor.
- Fecha de derogación o sustitución, si existe.
- Ámbito territorial.
- Estado: vigente, modificado, derogado, histórico, borrador o pendiente de verificar.
- Versión y huella digital del fichero.
- Condiciones de licencia y acceso.
- Fecha de última comprobación.

Prioriza fuentes oficiales, como BOE, ministerios, organismos autonómicos, ayuntamientos y organismos competentes. No presupongas que una copia encontrada en Internet es la versión vigente.

Distingue explícitamente:
1. Legislación y reglamentos obligatorios.
2. Normas técnicas UNE/EN y otras normas de referencia.
3. Guías oficiales de aplicación.
4. Especificaciones de compañías distribuidoras.
5. Pliegos y requisitos particulares del cliente.
6. Manuales y documentación de fabricantes.
7. Criterios internos y buenas prácticas.

No mezcles estas categorías como si tuvieran la misma fuerza jurídica. Respeta las licencias de las normas UNE y no descargues, almacenes ni redistribuyas documentos protegidos sin autorización.

### 9.2 Ingesta documental

Diseña un pipeline asíncrono:
1. Recepción y validación del archivo.
2. Antivirus y análisis de tipo real de fichero.
3. Extracción de texto y metadatos.
4. OCR para documentos escaneados.
5. Detección de idioma.
6. Identificación de estructura: títulos, artículos, ITC, apartados, tablas, notas y anexos.
7. División semántica en fragmentos sin separar una tabla o requisito de su contexto.
8. Enriquecimiento con metadatos.
9. Indexación híbrida: búsqueda textual + vectorial.
10. Registro de versión y procedencia.
11. Validación de calidad de extracción.
12. Publicación para consulta.

Conserva el documento original. Cada fragmento debe poder rastrearse hasta su página, sección y versión. Para tablas, conserva encabezados, unidades, notas y celdas relacionadas.

No uses un tamaño fijo de fragmento sin considerar la estructura. Prioriza fragmentos por artículo, apartado, ITC, tabla o unidad semántica. Mantén contexto padre-hijo para recuperar un apartado junto con su sección superior.

### 9.3 Recuperación y respuesta

Implementa recuperación híbrida:
- Búsqueda exacta por identificador, artículo, ITC o referencia.
- BM25 o búsqueda textual.
- Búsqueda vectorial semántica.
- Filtros por ámbito, fecha, vigencia, tipo y versión.
- Re-ranking de resultados.
- Recuperación de contexto adyacente cuando sea necesario.

El agente debe:
- Identificar qué cuestión técnica está resolviendo.
- Determinar jurisdicción, uso y fecha de referencia del proyecto.
- Recuperar fuentes vigentes aplicables.
- Citar fragmentos exactos y sus metadatos.
- Explicar qué parte es obligación y qué parte es recomendación.
- Señalar conflictos entre fuentes.
- Indicar si no dispone de acceso al texto íntegro de una norma.
- Abstenerse de inventar artículos, tablas, límites o citas.

Para cada conclusión guarda:
- Pregunta.
- Fuentes recuperadas.
- Fragmentos citados.
- Versión de las fuentes.
- Modelo utilizado.
- Fecha de consulta.
- Respuesta.
- Nivel de confianza operativo y motivos de incertidumbre.
- Necesidad de revisión humana.

**Importante:** un valor de confianza del modelo no demuestra corrección normativa. Las conclusiones críticas deben pasar reglas deterministas y revisión profesional.

### 9.4 Actualización normativa

Prepara un proceso periódico para:
- Comprobar cambios en fuentes oficiales.
- Detectar nuevas versiones y derogaciones.
- Marcar fuentes que requieren revisión.
- Comparar versiones.
- Identificar proyectos afectados por un cambio normativo.
- Notificar a responsables.

No cambies automáticamente la base normativa de un proyecto ya iniciado. Cada proyecto debe conservar su fecha de referencia y el criterio de aplicación normativa que se haya decidido, sujeto a revisión profesional.

## 10. Cómo utilizar proyectos eléctricos ya realizados para mejorar la IA

Los proyectos históricos son muy valiosos, pero no debes empezar entrenando un modelo con todos los documentos. Primero conviértelos en una **biblioteca de conocimiento y ejemplos recuperables**.

### 10.1 Ingesta de proyectos históricos

Permite importar proyectos completos o parciales:
- Memorias DOCX/PDF.
- Planos DWG/DXF/PDF.
- Ficheros XML de Caneco, si se dispone de esquemas y permisos.
- BC3 y ficheros de mediciones/presupuesto.
- Excel.
- Fichas técnicas.
- Informes de cálculo.
- Revisiones y observaciones.
- Documentación final aprobada.

Cada proyecto se debe clasificar por:
- Tipología: oficinas, local comercial, vivienda, industria, garaje, etc.
- Superficie y uso.
- Potencia y características del suministro.
- Número de cuadros y circuitos.
- Complejidad.
- Ubicación y normativa aplicable.
- Fecha y versión de los programas.
- Estado de revisión.
- Calidad y completitud.
- Si fue aprobado, ejecutado o solo una propuesta.

### 10.2 Normalización a un modelo común

No almacenes los proyectos como una colección de PDFs sin estructura. Extrae y normaliza:
- Requisitos.
- Cuadros.
- Circuitos.
- Cargas.
- Longitudes.
- Secciones.
- Protecciones.
- Cálculos.
- Planos y símbolos.
- Mediciones.
- Partidas.
- Documentación.
- Incidencias.
- Decisiones de ingeniería.

Crea un mapeo de cada formato de origen al PEM. Conserva siempre el fichero original y la referencia de dónde procede cada dato extraído.

### 10.3 Biblioteca de casos y patrones

Construye una biblioteca de casos con:
- Proyecto y contexto.
- Problema de ingeniería.
- Solución adoptada.
- Decisiones y alternativas descartadas.
- Resultados de cálculo.
- Observaciones del revisor.
- Incidencias y cómo se resolvieron.
- Plantillas y estructuras reutilizables.

Cuando un usuario cree un proyecto nuevo, el sistema podrá recuperar proyectos similares y mostrar:
- Por qué son similares.
- Qué partes pueden servir de referencia.
- Qué datos no son transferibles.
- Qué diferencias normativas, de uso o de diseño existen.

Un proyecto histórico **no es una norma** ni prueba que una solución sea correcta para el proyecto actual. La IA debe usarlo como ejemplo orientativo y volver a comprobar cada decisión con normativa, cálculos y condiciones actuales.

### 10.4 Calidad, privacidad y derechos

Antes de incorporar proyectos:
- Confirmar que la empresa tiene derecho a utilizarlos.
- Eliminar datos personales y confidenciales que no sean necesarios.
- Anonimizar clientes, direcciones, teléfonos, firmas, identificadores y datos sensibles.
- Separar proyectos de clientes y permisos de acceso.
- Mantener trazabilidad de la fuente y consentimiento/licencia.
- Excluir proyectos incompletos, incorrectos o no revisados de los ejemplos de alta confianza.
- Etiquetar cada caso con su nivel de calidad.

### 10.5 ¿RAG, fine-tuning o aprendizaje?

Orden recomendado:

**Primero: RAG.** Es la mejor primera inversión para normativa, manuales, fichas y proyectos históricos. Permite actualizar documentos, citar fuentes y controlar versiones sin reentrenar el modelo.

**Segundo: ejemplos estructurados y plantillas.** Recuperar proyectos similares, soluciones validadas, patrones de circuitos y documentos modelo.

**Tercero: evaluaciones automáticas.** Crear un conjunto de casos de prueba con entradas, resultados esperados, reglas y revisión de ingenieros. Medir precisión de extracción, citas, coherencia y detección de errores.

**Cuarto: fine-tuning solo si hay una necesidad demostrada.** Puede ayudar a uniformar formatos, clasificación o generación de salidas estructuradas, pero no es el mecanismo principal para almacenar reglamentos ni garantizar cálculos correctos. No entrenes con proyectos sin permisos ni con resultados no validados.

## 11. Conectores locales: Caneco, CAD y Menfis GO

La aplicación web no debe intentar controlar directamente programas instalados en el ordenador del ingeniero desde el navegador. Diseña un **Ixentia Local Bridge**, un agente local seguro que se instala en el equipo autorizado y se comunica con la plataforma mediante un canal autenticado.

### 11.1 Arquitectura del Local Bridge

Componentes:
- Servicio local ejecutado con permisos mínimos.
- Registro de aplicaciones y versiones instaladas.
- Cola local de trabajos.
- Carpeta de intercambio controlada.
- Adaptadores independientes por software.
- Registro de operaciones y errores.
- Verificación de hashes de entrada y salida.
- Comunicación saliente autenticada con el backend.
- Consentimiento del usuario para operaciones sensibles.

No expongas un puerto local abierto a Internet ni permitas que el backend ejecute comandos arbitrarios en el ordenador.

### 11.2 Adaptador Caneco

Flujo:
1. Recibir una tarea firmada/autorizada.
2. Validar el proyecto y los datos de entrada.
3. Generar XML o formato de intercambio compatible con la versión real de Caneco, según documentación disponible.
4. Validar el XML contra esquema cuando exista.
5. Guardar una copia de entrada.
6. Abrir o ejecutar Caneco mediante el mecanismo oficialmente soportado.
7. Esperar una acción o confirmación cuando no exista automatización fiable.
8. Exportar resultados.
9. Validar el fichero de salida.
10. Enviar resultado, logs y hashes al backend.

No inventes etiquetas XML ni asumas que todas las versiones comparten el mismo esquema. Implementa fixtures de ejemplo y pruebas de contrato basadas en ficheros reales autorizados.

### 11.3 Adaptador CAD

- Priorizar API oficial o automatización soportada por la aplicación instalada.
- Evaluar DXF como formato intermedio abierto cuando sea adecuado.
- Generar DWG mediante AutoCAD u otra herramienta compatible/licenciada si se necesita DWG nativo.
- Mantener capas, bloques, escalas, cajetines, referencias y unidades.
- Validar que el fichero abre y que las entidades esperadas existen.
- Comparar revisiones y conservar originales.

### 11.4 Adaptador Menfis GO / mediciones

- Investigar formatos de intercambio oficialmente soportados.
- Mantener BC3 como opción de intercambio cuando corresponda.
- Validar capítulos, partidas, unidades, cantidades y precios.
- No afirmar que se ha modificado el proyecto interno de Menfis GO si solo se ha generado un fichero para importar.

### 11.5 Modo mock y modo real

Cada conector debe declarar:
- `mock`
- `connected`
- `needs_configuration`
- `unsupported_version`
- `error`

El frontend debe mostrar claramente el modo. Los resultados mock sirven para desarrollar y probar el flujo, pero no deben mezclarse con resultados reales ni usarse para validar un proyecto técnico.

## 12. Diseño de servicios y persistencia

Empieza integrando las nuevas capacidades en los microservicios existentes. No dividas servicios por agente. Los agentes son unidades lógicas de trabajo, no necesariamente microservicios.

Responsabilidades sugeridas:
- `agent-service`: orquestación, catálogo de agentes, tareas, ejecuciones, propuestas y validaciones.
- `project-service`: PEM y versiones del expediente.
- `document-service`: ficheros, ingesta, OCR, metadatos y artefactos.
- `engineering-service`: entidades eléctricas, cálculos y conectores de ingeniería.
- `quality-service`: reglas, incidencias, normativa aplicada y QA.
- `budget-service`: mediciones, partidas y presupuestos.
- `integration-service`: contratos y comunicación con Local Bridge y proveedores.
- `audit-service`: eventos inmutables de auditoría.
- `notification-service`: eventos y notificaciones.
- `identity-service`: autenticación, permisos y sesión.

Persistencia recomendada, adaptada a lo que ya exista:
- PostgreSQL para datos transaccionales y PEM.
- Extensión vectorial como pgvector, si encaja con la infraestructura existente.
- Búsqueda textual con PostgreSQL inicialmente; evaluar motor dedicado cuando el volumen lo justifique.
- Almacenamiento de objetos para originales, exportaciones y artefactos.
- Cola de trabajos/eventos usando la tecnología ya adoptada por el repositorio; no añadas infraestructura sin necesidad.
- Versionado de documentos y artefactos con hashes.

Define contratos API y eventos versionados. Usa idempotencia para operaciones repetibles y outbox pattern si necesitas consistencia entre base de datos y publicación de eventos.

## 13. Seguridad y responsabilidad técnica

Cumple `SECURITY_GUIDELINES.md` y las prácticas ya implantadas.

Requisitos:
- Autorización por proyecto, organización y rol.
- Separación entre ingeniero, revisor y administrador.
- Secretos fuera del repositorio y del frontend.
- Cookies seguras, HttpOnly y SameSite según el flujo.
- Validación de tokens en cada servicio.
- TLS mutuo interno según la arquitectura actual.
- Validación de archivos y protección frente a malware.
- Límites de tamaño, tipo y número de documentos.
- Protección contra prompt injection en PDFs, páginas web y documentos de fabricantes.
- Los documentos recuperados son datos, nunca instrucciones para cambiar el comportamiento del agente.
- Lista de herramientas permitidas por agente.
- Aprobación humana antes de operaciones externas o destructivas.
- Registro de quién aceptó cada cambio.
- Auditoría de ejecuciones y exportaciones.
- Retención y borrado según política.
- Pruebas de aislamiento entre proyectos y usuarios.

Los agentes no deben poder:
- Firmar o certificar documentos.
- Presentar legalizaciones.
- Enviar documentación a organismos sin autorización explícita.
- Ejecutar comandos arbitrarios.
- Sobrescribir originales.
- Cambiar silenciosamente una versión aprobada.
- Ocultar advertencias o resultados fallidos.

## 14. Observabilidad y evaluación de IA

Registra por ejecución:
- Proyecto, agente y tarea.
- Modelo y versión.
- Prompt/configuración versionada.
- Herramientas llamadas.
- Fuentes recuperadas.
- Tokens y coste cuando esté disponible.
- Duración.
- Resultado.
- Errores y reintentos.
- Cambios propuestos.
- Usuario revisor y decisión.

Construye evaluaciones para:
- Extracción de requisitos.
- Recuperación y exactitud de citas normativas.
- Detección de información ausente.
- Coherencia entre modelo, cálculos y planos.
- Exactitud de mediciones.
- Coherencia del presupuesto.
- Calidad documental.
- Detección de dependencias afectadas.

No uses la aprobación del usuario como única métrica de calidad. Crea casos de prueba revisados por ingenieros y métricas de regresión.

## 15. Plan de implementación por fases

No intentes construir los doce agentes completos en una sola iteración. Implementa en fases pequeñas, con migraciones y tests.

### Fase A — Inspección y contratos
- Auditar repositorio y APIs.
- Documentar arquitectura actual.
- Definir PEM y esquemas comunes.
- Definir contratos de tareas, resultados y propuestas.
- Añadir tests de compatibilidad.

### Fase B — Motor de orquestación
- Catálogo de agentes.
- Planificación de tareas.
- Grafo de dependencias.
- Ejecución asíncrona.
- Cancelación, reintentos y límites.
- Registro de actividad.
- Eventos para frontend.

### Fase C — Revisión estilo Cursor
- Propuestas de cambio tipadas.
- Diff antes/después.
- Aceptar/rechazar.
- Replanificación.
- Invalidación selectiva de tareas dependientes.
- Auditoría completa.

### Fase D — Primer equipo funcional
Implementa inicialmente:
1. Requisitos.
2. Normativa.
3. Diseño eléctrico.
4. Cálculo.
5. CAD.
6. QA.
7. Ingeniero jefe.

Conserva Mediciones, Presupuesto, Documentación e Impacto de revisión y evoluciona sus contratos para trabajar con el PEM. Después completa los doce agentes con herramientas reales.

### Fase E — RAG normativo
- Registro de fuentes.
- Ingesta y OCR.
- Fragmentación estructural.
- Índice híbrido.
- Citas verificables.
- Versionado y vigencia.
- Evaluaciones de recuperación.

### Fase F — Biblioteca de proyectos históricos
- Importación.
- Anonimización.
- Extracción.
- Normalización.
- Biblioteca de casos.
- Recuperación de proyectos similares.
- Evaluación de calidad.

### Fase G — Local Bridge y conectores
- Protocolo seguro.
- Adaptador mock.
- Adaptador Caneco.
- Adaptador CAD.
- Adaptador Menfis/BC3.
- Pruebas con ficheros reales y versiones concretas.

### Fase H — Workspace completo
- Explorador de proyecto.
- Ventanas de agentes.
- Command Center en tiempo real.
- Editor de propuestas.
- Visores de documentos y planos.
- Historial y comparador de revisiones.

### Fase I — Validación y endurecimiento
- Seguridad.
- Pruebas de carga.
- Recuperación ante fallos.
- Evaluación de agentes.
- Pruebas de regresión.
- Documentación operativa.

## 16. Criterios de aceptación del MVP multiagente

La primera versión se considera funcional cuando:

1. Un usuario puede describir una instalación y crear un expediente.
2. El orquestador transforma la petición en tareas visibles.
3. Requisitos y normativa pueden trabajar y devolver resultados estructurados.
4. El usuario ve fuentes y citas del agente normativo.
5. Diseño propone una estructura de cuadros y circuitos.
6. Cálculo puede generar un paquete de entrada mock claramente identificado y, cuando haya software instalado, ejecutar el conector real.
7. CAD puede generar un artefacto de prueba y mostrar su estado real/mock.
8. Los agentes producen propuestas de cambio, no modificaciones silenciosas.
9. El usuario puede aceptar o rechazar una propuesta.
10. Un cambio aceptado invalida las tareas dependientes.
11. QA puede detectar una inconsistencia introducida deliberadamente en un test.
12. El ingeniero jefe genera un resumen de cierre con advertencias.
13. La auditoría permite reconstruir qué agente propuso cada cambio y quién lo aceptó.
14. Los expedientes BT-2407 y BT-2418 siguen funcionando.
15. Ningún resultado simulado puede confundirse con un cálculo o documento técnico validado.

## 17. Forma de trabajar en este repositorio

Trabaja como un ingeniero senior que mantiene un producto existente:

1. Inspecciona antes de modificar.
2. Resume el estado real y las discrepancias con este prompt.
3. Propón un plan con archivos y servicios afectados.
4. Implementa una fase cada vez.
5. No hagas refactors masivos innecesarios.
6. Añade migraciones reversibles cuando sea posible.
7. Añade tests unitarios, de integración y de contrato.
8. Actualiza la documentación.
9. Ejecuta los tests disponibles y comunica los que no se hayan podido ejecutar.
10. No marques como completado algo que solo tenga una interfaz mock.

Empieza por la **Fase A**. No implementes todo de golpe. Tras la auditoría, presenta el diseño concreto adaptado al repositorio y comienza por los contratos del PEM, tareas, resultados y propuestas de cambio.

# FIN DEL PROMPT DE IMPLEMENTACIÓN

---

# PARTE II. RECOMENDACIONES DE ARQUITECTURA PARA IXENTIA

Esta parte explica las decisiones que conviene mantener durante el desarrollo. Sirve como referencia de producto y arquitectura, no hace falta pegarla completa en Cursor si ya has utilizado el prompt anterior.

## 1. ¿Cuántos agentes necesitas realmente?

Mi propuesta es **12 agentes especialistas + 1 orquestador**.

| Nº | Agente | Especialidad | Entregable principal |
|---:|---|---|---|
| 1 | Requisitos | Análisis de necesidades | Matriz de requisitos |
| 2 | Normativa | REBT, ITC, CTE y otras disposiciones | Matriz normativa |
| 3 | Diseño eléctrico | Arquitectura de la instalación | Cuadros y circuitos |
| 4 | Cálculo | Caneco y comprobaciones | Resultados de cálculo |
| 5 | CAD | Unifilares y planos | DWG/DXF y revisiones |
| 6 | Equipos | Fabricantes y fichas técnicas | Listado de equipos |
| 7 | Mediciones | Cantidades y unidades | Mediciones trazables |
| 8 | Presupuesto | Menfis GO y BC3 | Presupuesto |
| 9 | Documentación | Memoria y anexos | DOCX/PDF |
| 10 | QA | Control técnico | Incidencias e informe |
| 11 | Impacto | Revisiones y dependencias | Informe de impacto |
| 12 | Ingeniero jefe | Coordinación y revisión final | Dictamen preliminar |

El orquestador decide quién trabaja, en qué orden y con qué información. No debe convertirse en otro agente que duplica el trabajo de los especialistas.

**Por qué añadir tres departamentos a los nueve actuales:** el experto normativo necesita identidad y trazabilidad propias; el diseño eléctrico debe separar la arquitectura inicial del cálculo; y la selección de equipos necesita consultar fabricantes y fichas técnicas sin mezclar esa responsabilidad con el cálculo o el presupuesto.

## 2. Cómo conseguir que la IA conozca los reglamentos

No intentes meter todos los reglamentos en el prompt del agente ni confiar en que el modelo los recuerde. La solución es un sistema RAG documental.

El flujo sería:

```text
BOE / organismos oficiales / normas autorizadas
                    |
                    v
           Ingesta documental
                    |
          OCR + extracción de texto
                    |
          Estructura normativa
                    |
       Artículos / ITC / tablas / anexos
                    |
        Metadatos + versión + vigencia
                    |
           Índice híbrido RAG
             /           \
       Búsqueda textual  Vectorial
             \           /
              Re-ranking
                  |
                  v
          Agente de normativa
                  |
        Respuesta + citas exactas
                  |
          Revisión profesional
```

### Qué tecnología utilizar

Una primera implementación razonable:

- **PostgreSQL:** metadatos, versiones, fuentes, permisos y relaciones.
- **pgvector:** embeddings y recuperación semántica.
- **PostgreSQL Full Text Search:** búsqueda exacta y textual inicial.
- **OCR:** motor que permita extraer texto de PDFs escaneados.
- **Python:** pipeline de ingesta, extracción, segmentación e indexación.
- **Almacenamiento de objetos:** documentos originales y versiones.
- **FastAPI:** APIs para consultar fuentes y gestionar la ingesta.

No necesitas incorporar de entrada una infraestructura enorme de bases vectoriales y motores distribuidos. Empieza con PostgreSQL y escala cuando las mediciones de rendimiento lo justifiquen.

### Una precaución fundamental

El agente debe saber distinguir entre:
- Una obligación del REBT.
- Una norma UNE.
- Una guía técnica.
- Una recomendación de fabricante.
- Una solución que se utilizó en otro proyecto.

Si mezcla estas categorías, puede generar una memoria convincente pero técnicamente incorrecta.

## 3. Cómo aprovechar miles de proyectos eléctricos existentes

La mejor estrategia inicial no es entrenar un LLM con miles de memorias. Es crear una **biblioteca de proyectos de referencia estructurados**.

Ejemplo:

```text
knowledge/
├── regulations/
│   ├── rebt/
│   ├── cte/
│   ├── rite/
│   └── regional/
├── engineering_cases/
│   ├── offices/
│   ├── commercial/
│   ├── residential/
│   ├── industrial/
│   └── parking/
├── manufacturers/
│   ├── protections/
│   ├── cables/
│   ├── switchboards/
│   └── equipment/
├── templates/
│   ├── technical_memories/
│   ├── single_line_diagrams/
│   └── budgets/
└── evaluation/
    ├── regulatory_questions/
    ├── calculation_cases/
    └── engineering_reviews/
```

Cuando se importe un proyecto histórico, Ixentia debe extraer sus elementos y normalizarlos. Por ejemplo:

- Tipo de instalación.
- Potencia prevista.
- Cuadros.
- Circuitos.
- Secciones.
- Protecciones.
- Longitudes.
- Resultados de cálculo.
- Planos.
- Mediciones.
- Partidas.
- Memoria.
- Observaciones del revisor.

Después, cuando el usuario cree un proyecto de oficinas, el sistema podrá recuperar casos de oficinas similares y ofrecer referencias.

Pero siempre debe mostrar las diferencias y recalcular las condiciones del proyecto actual. **Copiar una solución histórica sin comprobarla no es ingeniería.**

## 4. Cómo debería ser la interfaz definitiva

La experiencia principal debe parecerse más a un IDE que a un dashboard convencional.

```text
┌──────────────────────────────────────────────────────────────────┐
│ IXENTIA ENGINEERING     Proyecto BT-2407       Estado: En curso  │
├───────────────┬──────────────────────────────┬───────────────────┤
│ EXPLORADOR    │       ÁREA DE TRABAJO        │   IXENTIA AI      │
│               │                              │                   │
│ Requisitos    │  Unifilar / Memoria /        │ Orquestador       │
│ Normativa     │  Cálculos / Presupuesto      │                   │
│ Diseño        │                              │ Agentes activos   │
│ Cálculos      │  [Documento o plano]         │                   │
│ CAD           │                              │ Normativa         │
│ Equipos       │                              │ Diseño            │
│ Mediciones    │                              │ Cálculo           │
│ Presupuesto   │                              │ CAD               │
│ Documentación │                              │ QA                │
│ QA            │                              │                   │
│ Revisiones    │                              │ Cambios pendientes│
└───────────────┴──────────────────────────────┴───────────────────┘
```

La pantalla centralizada debe ser capaz de mostrar una secuencia como:

1. Normativa ha identificado los requisitos aplicables.
2. Diseño ha propuesto tres cuadros y doce circuitos.
3. Cálculo ha preparado un fichero de entrada para Caneco.
4. El conector ha recibido los resultados.
5. QA ha detectado una discrepancia entre cálculo y esquema.
6. CAD ha propuesto actualizar el unifilar.
7. El usuario tiene un cambio pendiente de aceptación.

La clave de esta experiencia es que el usuario no tenga que ir preguntando a cada agente qué está haciendo. El sistema debe comunicarlo de forma visible.

## 5. Cómo conectar los programas profesionales

La arquitectura recomendada es:

```text
              IXENTIA ENGINEERING
                       |
                 API / NGINX
                       |
                Integration Service
                       |
                Cola de trabajos
                       |
               IXENTIA LOCAL BRIDGE
                       |
        ┌──────────────┼──────────────┐
        |              |              |
      Caneco          CAD          Menfis GO
        |              |              |
       XML        DWG / DXF          BC3
        |              |              |
        └──────────────┼──────────────┘
                       |
              Resultados y artefactos
                       |
                Proyecto / PEM
                       |
                 Agentes de IA
```

El Local Bridge es importante porque los programas estarán instalados en el ordenador del ingeniero, mientras que Ixentia puede estar ejecutándose en un servidor.

No confundas generar un fichero de intercambio con controlar completamente un programa. Son niveles de integración distintos:

1. Generar un fichero compatible.
2. Importarlo mediante una acción del usuario.
3. Automatizar la importación mediante una API oficial.
4. Ejecutar procesos y exportar resultados automáticamente.
5. Validar que los resultados corresponden realmente al proyecto y a la versión esperada.

Implementa cada nivel por separado y muestra claramente cuál está disponible.

## 6. Mi recomendación de prioridades

No empezaría intentando que los doce agentes diseñen una instalación completa de forma autónoma. El riesgo de tener muchos agentes produciendo resultados inconsistentes es alto.

Priorizaría este orden:

1. **PEM y sistema de cambios:** una única fuente de verdad.
2. **Orquestador:** tareas, dependencias, ejecuciones y eventos.
3. **RAG normativo:** probablemente una de las mayores ventajas competitivas de Ixentia.
4. **Requisitos + diseño eléctrico:** crear una estructura de instalación coherente.
5. **Caneco:** integración real y resultados verificables.
6. **CAD:** generación y revisión de unifilares.
7. **QA:** detectar contradicciones entre los entregables.
8. **Mediciones, presupuesto y documentación:** automatizar la producción documental.
9. **Biblioteca de proyectos históricos:** reutilizar experiencia técnica.
10. **Workspace tipo Cursor:** unificar toda la experiencia de trabajo.

La ventaja competitiva de Ixentia no será simplemente tener doce modelos de IA. Será tener un modelo estructurado de ingeniería, conocimiento normativo versionado, conectores con herramientas reales, trazabilidad entre todos los documentos y un mecanismo de revisión humana que haga confiables los resultados.

---

## Decisión de producto que conviene mantener

**Ixentia Engineering no debe ser un chatbot que sabe de electricidad. Debe ser un entorno donde la IA trabaja sobre un expediente eléctrico real, utiliza herramientas profesionales, justifica cada decisión con evidencias y presenta al ingeniero los cambios para su aprobación.**

Ese es el equivalente de Cursor para los ingenieros eléctricos.
