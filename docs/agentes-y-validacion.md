# Agentes y validación de proyectos

El núcleo de la aplicación es una jerarquía de doce agentes. Cada uno es un departamento de ingeniería con su propia pestaña en el menú. Un proyecto es válido cuando una persona ha verificado el último trabajo de los doce.

El agente propone; la persona decide. Ningún agente da por bueno su propio trabajo ni el de otro.

Cómo trabajan los agentes (especialistas deterministas, orquestador, propuestas de cambio y ficheros) está en [workspace-ia.md](workspace-ia.md). Este documento cubre la validación humana.

## Jerarquía

| Fase | Departamento | `agent_id` | Necesita verificado antes |
| --- | --- | --- | --- |
| 1 Definición | Requisitos | `requirements-engineer` | Nada |
| 1 Definición | Normativa | `regulations` | Nada |
| 2 Diseño | Diseño eléctrico | `electrical-design` | Requisitos y Normativa |
| 2 Diseño | Cálculo eléctrico | `electrical-calculation` | Diseño eléctrico |
| 2 Diseño | CAD unifilar | `cad-unifilar` | Cálculo eléctrico |
| 2 Diseño | Equipos | `equipment` | Cálculo eléctrico |
| 3 Cuantificación | Mediciones | `measurement-engineer` | CAD unifilar y Equipos |
| 3 Cuantificación | Presupuesto | `budget-engineer` | Mediciones |
| 4 Entrega | Documentación | `documentation` | CAD unifilar y Presupuesto |
| 5 Control | QA técnico | `technical-qa` | Documentación |
| 5 Control | Impacto de revisión | `revision-impact` | Documentación |
| 6 Dirección | Ingeniero jefe | `chief-engineer` | QA técnico e Impacto de revisión |

La jerarquía vive en el servidor, en `apps/agent-service/agent_app/domain/validation.py`. El frontend tiene una copia descriptiva en `apps/web/src/lib/departments.ts` (nombre, icono, misión, comprobaciones e instrucción por defecto), pero la regla que cuenta es la del servidor.

## Estados

Hay un estado por proyecto y departamento.

| Estado | En pantalla | Significado |
| --- | --- | --- |
| sin fila | Sin ejecutar | El agente no ha trabajado en este proyecto |
| `pending` | Por verificar | Hay un trabajo nuevo esperando a una persona |
| `approved` | Verificado | Una persona lo ha dado por bueno |
| `rejected` | Rechazado | Una persona lo ha rechazado. Hay que repetir el trabajo |
| `outdated` | Repetir | Estaba verificado, pero algo anterior ha cambiado |

Reglas:

1. Ejecutar el agente de un departamento deja ese departamento en `pending`, aunque estuviera verificado.
2. Al ejecutar o rechazar un departamento, todos los departamentos posteriores que estuvieran verificados pasan a `outdated`. La dependencia es transitiva: repetir Cálculo eléctrico invalida CAD, Equipos, Mediciones, Presupuesto, Documentación, QA, Impacto y Jefe.
   Aceptar una propuesta de cambio de un agente también pasa a `outdated` los departamentos posteriores a ese agente, estuvieran verificados o por verificar, porque el PEM ha cambiado.
3. Solo se puede decidir sobre un trabajo en `pending`. Verificar o rechazar otra vez el mismo trabajo da 409.
4. Para verificar, todos los requisitos previos tienen que estar en `approved`. Si no, 409. Rechazar no exige requisitos previos.
5. Ejecutar un agente no exige requisitos previos. Se puede adelantar trabajo, pero no verificarlo.
6. El proyecto es válido cuando los doce están en `approved`.

Los proyectos que ya tenían verificados departamentos de la jerarquía antigua de nueve los conservan, pero no están completos hasta que Normativa, Diseño eléctrico y Equipos también estén verificados.

## Quién verifica

Verifican y rechazan los roles `admin` y `reviewer`, igual que en las aprobaciones de calidad. El rol sale del JWT. Un `engineer` puede ejecutar agentes, pero recibe 403 al verificar. La interfaz desactiva los botones para ese rol, y el servidor lo vuelve a comprobar.

Cada decisión se guarda dos veces:

- `agent_validations`: el estado actual. Una fila por `tenant_id`, `project_id` y `agent_id`, con restricción única.
- `agent_reviews`: historial que solo se amplía. Quién decidió, qué decidió, sobre qué ejecución y con qué comentario.

Además se escribe un log `agent.review` con el departamento y la decisión, sin el comentario.

## API

Todas las rutas validan el JWT y filtran por el `tenant_id` del token.

| Método y ruta | Qué hace |
| --- | --- |
| `GET /api/v1/agents/departments` | Lista los doce departamentos con fase y requisitos previos |
| `GET /api/v1/agents/catalog` | Lo mismo, con nombre, skills y conectores de cada agente |
| `POST /api/v1/agents/runs` | Ejecuta un agente con el proveedor de lenguaje (mock o Claude). Con `project_id`, el agente tiene que ser un departamento (si no, 404) y actualiza la validación |
| `POST /api/v1/agents/orchestrations` | Ejecuta uno o varios especialistas deterministas sobre el PEM. Ver [workspace-ia.md](workspace-ia.md) |
| `GET /api/v1/agents/runs?project_id=` | Últimas 100 ejecuciones, opcionalmente de un proyecto |
| `GET /api/v1/agents/runs/{id}` | Una ejecución |
| `GET /api/v1/agents/validations?project_id=` | Estado de validación por proyecto y departamento |
| `POST /api/v1/agents/validations/{project_id}/{agent_id}/review` | Verifica o rechaza. Cuerpo `{"decision": "approved" \| "rejected", "comment": "..."}` |

`ReviewIn` usa `extra="forbid"`, `decision` con patrón cerrado y comentario de 500 caracteres como máximo. Los errores al cliente son genéricos: 403, 404 o 409 sin detalle interno.

Si la validación es de otro tenant, la respuesta es 404, igual que si no existiera.

## Pantallas

- **Barra lateral.** Grupo "Departamentos" con los doce, el número de fase y un punto de color con el estado en el proyecto activo. Encima se ve el código del proyecto activo.
- **Página de departamento** (`pages/Department.tsx`). Cabecera con la misión y el selector de proyecto, las tres comprobaciones del agente, el trabajo del departamento (unifilar, cálculo, mediciones, presupuesto, entregables, incidencias, cambios o dictamen) y, a la derecha, el panel del agente.
- **Panel del agente** (`components/AgentPanel.tsx`). De qué depende y en qué estado está cada requisito previo, la instrucción, el botón de ejecutar (lanza el especialista determinista por el orquestador), el último trabajo (resumen, bloqueos, preguntas, riesgos, acciones, citas, ficheros, versión del PEM, confianza y proveedor) y la verificación: comentario, Verificar y Rechazar.
- **Agentes IA** (`pages/Agents.tsx`). Supervisión: grafo de la jerarquía coloreado por estado, matriz de proyectos por departamentos e historial de trabajos del proyecto con el comentario de la revisión. Pulsar un nodo o una celda abre ese departamento en ese proyecto.
- **Ficha de proyecto.** La primera pestaña, "Validación", enseña la cadena por fases y el avance x/12.
- **Command Center y Proyectos.** Proyectos validados, trabajos por verificar y avance de validación por tarjeta.

## Knowledge Studio

Los doce departamentos aparecen también en Knowledge Studio como agentes del sistema, en solo lectura, con sus skills, herramientas y fuentes. Allí se pueden probar sobre un proyecto sin que el resultado cuente: la prueba no deja el departamento en `pending`, no crea propuestas y no guarda ficheros.

Los agentes que crea una organización en Knowledge Studio no entran en esta jerarquía ni en la validación a 12. Si el servidor tiene Claude configurado se pueden probar, y lo que propongan no se aplica solo. Ver [agent-management.md](agent-management.md) y [knowledge-security.md](knowledge-security.md).

## Qué no hace

Los especialistas calculan con fórmulas de estimación preliminar (ver [workspace-ia.md](workspace-ia.md)). No sustituyen a Caneco ni a un cálculo firmado, y Caneco, ZWCAD y Menfis siguen siendo mock aunque el departamento esté verificado. Con `POST /api/v1/agents/runs` y `MockLLMProvider`, la salida sigue siendo un borrador fijo con confianza 0,2.

Verificar a Ingeniero jefe no firma el proyecto ante nadie. Es la decisión interna de que los doce trabajos están revisados.
