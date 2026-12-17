# Gestión de agentes (Knowledge Studio, fase 2)

Cómo se definen, versionan y publican los agentes desde Knowledge Studio. Lo que aquí no aparece no está hecho. El plan general está en [knowledge-studio.md](knowledge-studio.md).

## Dos clases de agente

| | Agentes del sistema | Agentes configurables |
| --- | --- | --- |
| Cuántos | Los 12 del flujo (Requisitos … Ingeniero jefe) | Los que cree cada organización |
| Tipo | Determinista | LLM o híbrido |
| Dónde está la lógica | `application/specialists.py` | Configuración guardada en base de datos |
| Edición | Solo lectura | Edición con versiones |
| Ejecución | Orquestador y pestaña Pruebas | Pestaña Pruebas, si hay Claude configurado. No entra en el orquestador |
| Entran en la validación a 12 | Sí | No. No hay segunda jerarquía |

Los agentes del sistema se materializan por tenant la primera vez que alguien abre Knowledge Studio. Su configuración (skills, herramientas, conocimiento, fase y dependencias) sale del código con `system_config()`. Si el código cambia, la siguiente lectura crea una versión nueva con la nota «Actualizado con la configuración del código»; el historial anterior no se toca.

Para variar un agente del sistema se duplica: la copia nace como agente híbrido en borrador, con unas instrucciones de partida y las mismas skills, herramientas y conocimiento.

## Estados

| Estado | Cuándo |
| --- | --- |
| Borrador | Al crear o duplicar. Nunca se ha publicado |
| Activo | Publicado. Los del sistema siempre lo están |
| Desactivado | Publicado y apagado a mano |
| Archivado | Retirado. No se edita; se puede desarchivar |
| Procesando, Error | Reservados. La prueba con modelo no cambia el estado del agente |

Transiciones (`POST /agents/{id}/status` con `action`):

- `publish`: exige instrucciones de al menos 20 caracteres, herramientas, conocimiento y modelo del catálogo, y que todas las skills asignadas estén activas. Publica la versión actual.
- `disable` (de activo) y `enable` (de desactivado).
- `archive` desde cualquier estado; `unarchive` vuelve a borrador si nunca se publicó, o a desactivado si sí.

Borrar solo se permite en agentes propios que nunca se han publicado. Un agente publicado se archiva, no se borra, para no perder su historial.

## Versiones

Cada guardado crea una versión inmutable en `studio_agent_versions` con la configuración completa, una nota opcional, el autor y la fecha. El guardado lleva `base_version`: si otra persona guardó antes, la respuesta es 409 y no se pisa su trabajo.

- `current_version`: la última guardada.
- `published_version`: la que está publicada. Editar un agente activo crea una versión nueva sin publicarla.
- Restaurar copia una versión antigua como versión nueva; no borra nada.
- La pestaña Historial compara dos versiones línea a línea (instrucciones y configuración).

## Configuración (`AgentConfig`, esquema v1)

| Campo | Límite |
| --- | --- |
| `name` | 2 a 80 caracteres |
| `description` | Hasta 500 |
| `kind` | `llm` o `hybrid` en los propios; `deterministic` solo en los del sistema |
| `department` | Etiqueta de hasta 40 caracteres. Agrupa; no cambia la jerarquía |
| `instructions` | Markdown, hasta 20 000 caracteres. Se guardan como datos |
| `skills` | Hasta 20, con versión fijada o la última |
| `tools`, `knowledge` | Hasta 20 identificadores del catálogo |
| `model` | Solo modelos configurados en el servidor |
| `limits` | Pasos (1 a 20) y tiempo máximo (5 a 300 s) |
| `output_schema` | Siempre `AgentResult` |

El modelo Pydantic tiene `extra="forbid"`. Un identificador que no esté en el catálogo de herramientas o de conocimiento devuelve 422.

## Pantallas

- **Panel**: agentes, skills, herramientas reales, fragmentos del REBT, proveedor de modelos y actividad reciente.
- **Agentes**: directorio con búsqueda y filtros por tipo, estado y origen.
- **Detalle**: pestañas Resumen, Instrucciones (editor y vista previa), Skills, Conocimiento, Herramientas, Pruebas e Historial.
- **Agent Builder**: cinco pasos (datos, instrucciones, skills, conocimiento, herramientas). El agente nace en borrador. «Generar configuración con IA» pide un borrador al modelo y no lo guarda; el botón se activa solo si el servidor tiene un modelo.

La vista previa de Markdown usa un renderizador propio que genera elementos de React. No interpreta HTML ni enlaces y no usa `dangerouslySetInnerHTML`.

## Pruebas

`POST /agents/{id}/test` ejecuta un agente del sistema activo sobre una copia del modelo eléctrico de un proyecto:

- El modelo se pide a project-service con el token del usuario (canje de token, `aud` del destino).
- El especialista corre en un hilo con 20 s de límite y como mucho 4 pruebas a la vez por proceso.
- La respuesta lleva `persisted: false`. No se guardan resultados ni ficheros, no se crean propuestas y el expediente no cambia. Solo queda un evento «probado» en la actividad.

Un agente configurable en borrador o activo se prueba con el mismo endpoint si hay modelo. El proyecto es opcional salvo que el agente tenga la herramienta de lectura. La respuesta lleva `mode: llm`, `persisted: false` y las citas que sobrevivieron a la validación. Sin modelo, 503. No se simula una respuesta.

`POST /agents/generate` (solo admin) devuelve slug, configuración y avisos. No crea el agente.

## API

Prefijo `/api/v1/agents/studio`. Todas las rutas validan el JWT del agent-service y filtran por el `tenant_id` del token.

| Método y ruta | Rol |
| --- | --- |
| `GET /overview`, `/tools`, `/knowledge`, `/models` | Cualquiera |
| `GET /agents`, `/agents/{id}`, `/agents/{id}/versions` | Cualquiera |
| `POST /agents`, `PUT /agents/{id}` | Admin |
| `POST /agents/{id}/duplicate`, `/status`, `/restore` | Admin |
| `DELETE /agents/{id}` | Admin |
| `POST /agents/{id}/test` | Admin, revisor, ingeniero |
| `POST /agents/generate`, `GET /knowledge/search` | Generar: admin. Buscar: cualquiera |

Los errores al cliente son genéricos (`agent`, `slug`, `version`, `system`, `status`…), sin trazas.

## Tablas

`studio_agents`, `studio_agent_versions` y `studio_events`, en la base de datos de agent-service. Se crean con `create_all` al arrancar; no hay migración aparte. Claves únicas por tenant y slug, y por tenant, agente y versión.

## Limitaciones

- Los agentes configurables se prueban, pero no entran en el orquestador ni en la validación a 12. Sin clave de Anthropic no se ejecutan.
- agent-service filtra por tenant en cada consulta, pero no tiene RLS de PostgreSQL como project-service.
- La caché de sincronización de agentes del sistema es por proceso: si se cambian los ficheros sin reiniciar, se recogen al reiniciar el servicio.
