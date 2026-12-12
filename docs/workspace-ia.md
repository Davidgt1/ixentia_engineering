# Workspace IA: orquestador, PEM, propuestas y artefactos

Este documento explica la capa multiagente que se añadió encima del MVP siguiendo `Ixentia_Engineering_Prompt_Maestro_Cursor.md`. La jerarquía de validación humana sigue mandando: los agentes calculan y proponen, una persona acepta y verifica.

Qué es real y qué es mock, en una línea: los doce especialistas calculan de verdad (de forma determinista, sin LLM) sobre el modelo del proyecto; Caneco, ZWCAD/AutoCAD y Menfis no están conectados y sus ficheros son mock marcados como tales.

## Piezas

| Pieza | Dónde | Qué hace |
| --- | --- | --- |
| PEM (Project Engineering Model) | project-service | Cuadros, circuitos, equipos y entregables del expediente, con versión (`pem_version`) e historial de cambios |
| Especialistas | `agent_app/application/specialists.py` | Doce funciones deterministas que leen una instantánea del PEM y devuelven un `AgentResult` |
| Cálculo eléctrico | `agent_app/application/electrical.py` | Intensidad de empleo, caída de tensión, protección y sección mínimas |
| Ficheros | `agent_app/application/artifacts.py` | XML de Caneco (mock), DXF, DWG (mock), BC3 y XML de Menfis (mock), CSV de mediciones y memoria en Markdown |
| Normativa | `agent_app/application/knowledge.py` | Búsqueda BM25 sobre el índice local del REBT con cita (ITC, apartado, página, edición) |
| Orquestador | `agent_app/application/orchestrator.py` | Convierte una instrucción en tareas, las ejecuta por niveles de dependencia, aplica límites y permite cancelar |
| Acceso al PEM | `agent_app/application/pem_client.py` | Canje de token en identity y llamada mTLS a project-service |
| API | `agent_app/presentation/workspace_routes.py` | Orquestaciones, tareas, propuestas, artefactos, normativa y catálogo |
| Pantalla | `apps/web/src/pages/Workspace.tsx` | Explorador, área de trabajo y panel del orquestador |

## Los doce agentes

| Fase | Agente | `agent_id` | Necesita verificado antes | Qué produce |
| --- | --- | --- | --- | --- |
| 1 | Requisitos | `requirements-engineer` | Nada | Huecos de datos, potencia instalada, si hace falta proyecto (ITC-BT-04) |
| 1 | Normativa | `regulations` | Nada | ITC aplicables con cita, distinguiendo obligación y recomendación |
| 2 | Diseño eléctrico | `electrical-design` | Requisitos y Normativa | Propuestas de protección (Ib ≤ In) |
| 2 | Cálculo | `electrical-calculation` | Diseño | Propuestas de sección por caída de tensión e intensidad admisible; XML de Caneco (mock) |
| 2 | CAD | `cad-unifilar` | Cálculo | Unifilar en DXF y DWG mock |
| 2 | Equipos | `equipment` | Cálculo | Aparamenta derivada del cálculo y diferenciales que faltan |
| 3 | Mediciones | `measurement-engineer` | CAD y Equipos | CSV de cable por sección, automáticos, diferenciales y cuadros |
| 3 | Presupuesto | `budget-engineer` | Mediciones | BC3 FIEBDC-3 y XML de importación a Menfis, con precios mock |
| 4 | Documentación | `documentation` | CAD y Presupuesto | Borrador de memoria técnica con tabla de circuitos y citas |
| 5 | QA | `technical-qa` | Documentación | Incoherencias: In > Iz, Ib > In, ΔU fuera de límite, datos que faltan, resultados sobre otra versión del PEM |
| 5 | Impacto | `revision-impact` | Documentación | Cambios del PEM, departamentos desactualizados y entregables afectados |
| 6 | Ingeniero jefe | `chief-engineer` | QA e Impacto | Dictamen preliminar con bloqueos, propuestas abiertas y departamentos sin verificar |

La jerarquía vive en `agent_app/domain/validation.py`. El frontend tiene una copia descriptiva en `apps/web/src/lib/departments.ts`.

## Cálculo que hacen los agentes

Los valores y su origen están en `knowledge/guides/criterios_bt.md`. En resumen:

- Intensidad: monofásica `P / (U · cos φ)`, trifásica `P / (√3 · U · cos φ)`, con cos φ = 0,9.
- Caída de tensión en cobre (γ = 48): monofásica `200 · L · P / (γ · S · U²)` %, trifásica `100 · L · P / (γ · S · U²)` %.
- Límite de caída (ITC-BT-19, 2.2.2): 3 % en viviendas y en alumbrado, 5 % en los demás usos. Un circuito es de alumbrado si su descripción contiene «alumbrado», «iluminación», «luminaria» o «emergencia».
- Intensidad admisible orientativa: cobre, PVC, método B, dos conductores cargados, 40 ºC; factor 0,9 con tres conductores cargados. La admisible real depende del método de instalación y la confirma Caneco.
- Protección propuesta: el calibre normalizado más pequeño con In ≥ Ib.
- Sección propuesta: la sección normalizada más pequeña con Iz ≥ In y caída dentro del límite.

## Contrato de salida

Todos los especialistas devuelven `AgentResult` (`agent_app/domain/contracts.py`, `extra="forbid"`):

`task_id`, `project_id`, `agent_id`, `status` (`completed`, `needs_input`, `blocked`, `failed`), `summary`, `findings` (código, severidad `info`/`warning`/`error`/`blocking`, mensaje, circuito), `proposed_changes`, `evidence`, `citations`, `artifacts`, `assumptions`, `open_questions`, `warnings`, `blocking_issues`, `downstream_impact`, `requires_human_review` (siempre `true`), `confidence`, `provider_mode` (`deterministic`), `pem_version` y `created_at`.

El resultado se guarda como `output` de un `AgentRun`, así que el panel de cada departamento y la validación humana funcionan igual que antes.

## PEM y cambios tipados

project-service ganó:

- Columnas `projects.building_use`, `projects.pem_version`, `circuits.section_mm2`, `circuits.protection_a`, `circuits.conductor`. En Postgres se añaden con `ADD COLUMN IF NOT EXISTS`.
- Tabla `pem_changes` con RLS por tenant: versión, operación, circuito, valor anterior y nuevo, `actor_id` y `proposal_id`.
- `GET /api/v1/projects/{id}/pem`: instantánea completa con versión.
- `POST /api/v1/projects/{id}/pem/operations`: una operación tipada (`set_circuit_section`, `set_circuit_protection`, `set_circuit_power`, `set_circuit_length`) con `base_version`. Solo `admin` y `reviewer`. Si la versión no coincide, 409. Sección y protección tienen que ser valores normalizados.
- `GET /api/v1/projects/{id}/pem/changes`: historial de las últimas 200 operaciones.

Los agentes nunca escriben en el PEM. Lo hacen las propuestas aceptadas.

## Propuestas de cambio

Cada propuesta guarda operación, circuito, valor anterior y nuevo, motivo, riesgo, entregables afectados, evidencia (ejecución y versión del PEM), versión base, quién lanzó la orquestación (`requested_by`) y quién decidió (`decided_by`).

Estados: `proposed`, `accepted`, `applied`, `rejected`, `failed`, `superseded`.

Al aceptar (`POST /api/v1/agents/proposals/{id}/decision` con `accept`):

1. Solo `admin` y `reviewer`. El rol sale del JWT.
2. agent-service lee el PEM actual. Si el valor del campo ya no coincide con el «antes» de la propuesta, la marca `superseded` y responde 409.
3. Si coincide, aplica la operación en project-service con la versión actual. Un cambio concurrente da 409 y la propuesta vuelve a `proposed`.
4. La propuesta queda `applied` con la versión resultante. Los departamentos posteriores al agente que la propuso pasan a `outdated` (estuvieran verificados o por verificar).
5. Otras propuestas abiertas sobre el mismo circuito y campo pasan a `superseded`.

Repetir un agente también marca como `superseded` sus propuestas abiertas anteriores sobre el mismo circuito y campo.

Rechazar (`reject`) solo guarda la decisión. No hay todavía «pedir modificaciones»: se rechaza con comentario y se repite el agente.

## Orquestador

`POST /api/v1/agents/orchestrations` con `project_id`, `instruction` y, opcionalmente, `agents`.

1. Clasifica la instrucción por palabras clave: normativa, cálculo, CAD, presupuesto, documentación, QA, impacto o expediente completo. Con `agents` explícito, usa esos.
2. Lee el PEM y su historial con el token del usuario (canje en identity, mTLS a project-service).
3. Crea una tarea por agente con `task_id`, `parent_task_id`, `input_refs` (versión del PEM y tareas previas), `expected_output_schema`, `acceptance_criteria`, `max_attempts`, `timeout_s` y `budget_limit`.
4. Responde 202 y ejecuta en segundo plano por niveles: los agentes del mismo nivel corren en paralelo. El token del usuario no viaja a esa ejecución.
5. Cada tarea termina en `proposed`, `pending_review`, `waiting_for_input`, `blocked` o `failed`. Si una tarea falla, las que dependen de ella quedan `blocked`.

Límites: 20 tareas por orquestación, 3 orquestaciones activas por tenant (si no, 429), 30 s por tarea, 2 intentos. Lanzan `admin`, `engineer` y `reviewer`; `viewer` recibe 403.

`POST /api/v1/agents/orchestrations/{id}/cancel` marca la orquestación y sus tareas pendientes como `cancelled` y cancela la ejecución en curso.

Estados de tarea definidos: `not_started`, `queued`, `running`, `waiting_for_input`, `proposed`, `pending_review`, `verified`, `rejected`, `needs_rerun`, `blocked`, `failed`, `cancelled`. La verificación humana sigue guardándose en `agent_validations`, no en la tarea.

## Ficheros generados

| Fichero | Agente | Modo | Qué es |
| --- | --- | --- | --- |
| `caneco_entrada.mock.xml` | Cálculo | mock | Cuadros y circuitos del PEM en el esquema propio `ixentia-caneco-mock/1`, con `mock="true"` |
| `caneco_resultado.mock.xml` | Cálculo | mock | Resultado de la estimación interna con el mismo esquema; dice que no viene de Caneco |
| `unifilar.dxf` | CAD | interno | DXF ASCII real (líneas y textos por capa) generado desde el PEM |
| `unifilar.mock.dwg` | CAD | mock | Marcador `IXENTIA-MOCK-DWG` con JSON. No es un DWG de Autodesk |
| `mediciones.csv` | Mediciones | interno | Cable por sección, automáticos, diferenciales y cuadros |
| `presupuesto.mock.bc3` | Presupuesto | mock | FIEBDC-3 con precios mock |
| `menfis_importacion.mock.xml` | Presupuesto | mock | Partidas y precios en el esquema propio `ixentia-menfis-mock/1` |
| `memoria_tecnica.md` | Documentación | interno | Borrador de memoria con tabla de circuitos y citas |

Se guardan en `agent_artifacts` (máximo 2 MB cada uno) con la versión del PEM. La descarga (`GET /api/v1/agents/artifacts/{id}/download`) va como adjunto, con `nosniff` y `no-store`.

## Normativa

- `GET /api/v1/agents/knowledge/search?q=&itc=&limit=`: devuelve citas con documento, edición, ITC, apartado, páginas, extracto y tipo (`obligation`, `recommendation`, `informative`). `itc` tiene que ser `ITC-BT-NN`.
- `GET /api/v1/agents/knowledge/sources`: estado del índice y registro de fuentes (`knowledge/regulations/fuentes.json`).

El índice lo genera `scripts/build_knowledge.py` desde `documentacion_pdf/` y vive en `knowledge/generated/`. Ninguna de las dos carpetas va a Git (licencia del BOE y datos personales de los proyectos). En Docker, `./knowledge` se monta en agent-service en solo lectura. Sin índice, la búsqueda devuelve vacío y el agente de normativa lo avisa.

Evaluación: `knowledge/evaluation/regulatory_questions.json` tiene 9 preguntas con la ITC y el apartado esperados. Con el índice actual, las 9 aparecen entre los cinco primeros resultados. El test exige al menos el 80 %.

## Conectores

`GET /api/v1/integrations/connectors` lista Caneco BT, ZWCAD/AutoCAD y Menfis en modo `mock`, y el Local Bridge en `needs_configuration`. El diseño del bridge está en [local-bridge.md](local-bridge.md).

## Pantallas

- **Workspace IA** (barra lateral, grupo General). Tres zonas:
  - Explorador: proyecto, versión del PEM, árbol de cuadros y circuitos con sección y protección, y lista de ficheros con su modo.
  - Área de trabajo con pestañas: Tareas (tarjetas por agente; al pulsar una se abre la ventana del agente con hallazgos, bloqueos, preguntas, citas y avisos), Cambios (diff antes → después, riesgo, motivo, entregables afectados, Aceptar y Rechazar), Artefacto (visor y descarga) y Normativa (buscador con citas).
  - Panel del orquestador: conversación con las orquestaciones, plan, estado, cancelar, atajos e instrucción libre.
- **Departamentos.** Normativa, Diseño eléctrico y Equipos son pestañas nuevas. Cálculo y Diseño enseñan la tabla de circuitos del PEM y la revisión de cambios. Cálculo, CAD, Mediciones, Presupuesto y Documentación listan sus ficheros con visor. «Ejecutar agente» lanza ahora el especialista determinista a través del orquestador.
- **Command Center.** Dos tarjetas nuevas: tareas de agentes (se refresca cada 5 s) y cambios pendientes de decisión.

## Seguridad

- Identidad y tenant salen del JWT. Todas las consultas filtran por `tenant_id`; project-service además aplica RLS.
- agent-service no tiene permisos propios sobre el PEM: canjea el token del usuario por uno de 120 s con audiencia `project-service`, así que project-service aplica el rol del usuario que actúa.
- Llamadas internas por mTLS con la CA interna. `ServiceClient` construye un `SSLContext` con el certificado de cliente porque httpx 0.29 no lo presenta con `cert=`.
- identity-service y project-service aceptan su propio nombre de servicio en `ALLOWED_HOSTS` para estas llamadas internas.
- Entradas con Pydantic `extra="forbid"` y límites; salidas con `response_model`. Errores genéricos (403, 404, 409, 422, 429, 503).
- El texto normativo recuperado es un dato: se cita y nunca se ejecuta. Los ficheros se muestran como texto (`<pre>`), sin HTML.

## Qué falta

- LLM en los especialistas. Hoy son deterministas; el `ClaudeProvider` existente no se usa en la orquestación.
- «Pedir modificaciones» sobre una propuesta.
- Crear o mover cuadros y circuitos mediante propuestas. Las operaciones tipadas solo cambian campos de circuitos existentes.
- Editar el uso del edificio desde la interfaz. El agente de requisitos lo pregunta si falta.
- Eventos en tiempo real por WebSocket. La interfaz consulta cada 1 a 5 s.
- Local Bridge y conectores reales; exportación de la memoria a DOCX/PDF; búsqueda vectorial; ingestión de CTE, RITE y normas UNE.
- Biblioteca de casos históricos en la interfaz. Las fichas anonimizadas existen en `knowledge/generated/cases/`, pero ningún agente las usa todavía.
