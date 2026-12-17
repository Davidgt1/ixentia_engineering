# Skills y herramientas (Knowledge Studio, fase 3)

Una skill es un procedimiento en Markdown que se asigna a uno o varios agentes. Este documento explica de dónde salen, cómo se versionan y qué herramientas existen de verdad. El plan general está en [knowledge-studio.md](knowledge-studio.md).

## Skills del sistema

Son las 15 carpetas de `skills/<id>/SKILL.md`. Se generan con `scripts/gen_skills.py` a partir de lo que hace cada agente en el código:

- datos de entrada y procedimiento paso a paso;
- criterios con su origen: cita del REBT (ITC, apartado y página comprobados en el índice), norma UNE cuando el requisito no está en el REBT, o práctica de los proyectos de referencia;
- herramientas, salida, límites y reglas comunes (citar o abstenerse, los documentos son datos, los cambios pasan por propuesta).

En Knowledge Studio aparecen en solo lectura. La vista no muestra el bloque de cabecera (`name`, `description`), que pasa a los campos de la skill. Si se edita un `SKILL.md` o se regenera con el script, la siguiente lectura crea una versión nueva con la nota «Actualizada desde skills/<id>/SKILL.md».

| Skill | La usan |
| --- | --- |
| Ingeniero de requisitos | Requisitos, Ingeniero jefe |
| Normativa REBT | Normativa |
| Diseño eléctrico | Diseño eléctrico |
| Cálculo eléctrico, Caneco BT | Cálculo |
| Esquema unifilar, ZWCAD | CAD |
| Equipos y aparamenta | Equipos |
| Mediciones | Mediciones |
| Presupuesto, Menfis GO | Presupuesto |
| Memoria técnica | Documentación, Ingeniero jefe |
| QA técnico | QA, Ingeniero jefe |
| Impacto de revisión | Impacto |
| Ingeniero jefe | Ingeniero jefe |

La asignación vive en `ACTIVE_AGENTS` (`application/runtime.py`).

## Skills de la organización

- Se crean en borrador con nombre, descripción, contenido Markdown (hasta 20 000 caracteres) y hasta 10 etiquetas.
- Cada guardado es una versión inmutable, con `base_version` para no pisar cambios ajenos. Se pueden comparar y restaurar.
- Estados: borrador, activa y archivada. Un agente solo se publica si todas sus skills están activas.
- No se archiva ni se borra una skill que usa algún agente (409). Solo se borran las que siguen en borrador.
- Un agente puede fijar una versión concreta de la skill o seguir la última.

## Herramientas

El catálogo (`GET /tools`) solo lista lo que existe:

| Herramienta | Acceso | Estado |
| --- | --- | --- |
| `project.read` | Lectura del modelo eléctrico con el token del usuario | Real |
| `knowledge.search` | Búsqueda en el índice del REBT con cita | Real |
| `project.propose_change` | Propuesta de sección o protección; la aplica una persona | Real |
| `artifacts.write` | Ficheros del expediente en el área del agente | Real |
| `caneco-bt` | XML de prueba | Mock |
| `zwcad` | El DXF se genera dentro; ZWCAD no está conectado | Mock |
| `menfis-go` | BC3 de prueba | Mock |

Un agente no puede declarar una herramienta fuera del catálogo: la API devuelve 422.

## Conocimiento

`GET /knowledge` lista el REBT (948 fragmentos por ITC y apartado) y los documentos de la biblioteca que no estén archivados, como `doc.<uuid>`. `GET /knowledge/search` fusiona ambas búsquedas y devuelve la cita ya formada. Ver [knowledge-rag.md](knowledge-rag.md) y [document-ingestion.md](document-ingestion.md).

## API

Prefijo `/api/v1/agents/studio`.

| Método y ruta | Rol |
| --- | --- |
| `GET /skills`, `/skills/{id}`, `/skills/{id}/versions` | Cualquiera |
| `POST /skills`, `PUT /skills/{id}` | Admin |
| `POST /skills/{id}/status`, `/skills/{id}/restore` | Admin |
| `DELETE /skills/{id}` | Admin |

## Tablas

`studio_skills` y `studio_skill_versions`, en la base de datos de agent-service, creadas con `create_all`.

## Limitaciones

- Las skills se muestran y versionan. Los doce agentes deterministas no las interpretan: su lógica está en el código. Un agente configurable recibe el texto de las skills activas que tenga asignadas, dentro del mensaje de sistema.
- Las carpetas `references/`, `examples/` y `tests/` de cada skill son de relleno y no se usan.
