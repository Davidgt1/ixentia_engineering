# Knowledge Studio

Sección de la aplicación para gestionar agentes, skills y conocimiento técnico. Este documento recoge el diagnóstico del repositorio, el plan por fases y el estado real de cada fase. Manda `SECURITY_GUIDELINES.md` si algo choca.

## Estado por fases

| Fase | Contenido | Estado |
| --- | --- | --- |
| 1 | Diagnóstico y plan | Hecho (este documento) |
| 2 | Gestión de agentes: directorio, detalle, versiones, Agent Builder | Hecho. Ver [agent-management.md](agent-management.md) |
| 3 | Skills versionadas, herramientas reales, pruebas de agentes | Hecho. Ver [agent-skills.md](agent-skills.md) |
| 4 | Document Intelligence: biblioteca, subida, pipeline asíncrono | Hecho. PyMuPDF, sin OCR. Ver [document-ingestion.md](document-ingestion.md) |
| 5 | RAG con citas | Hecho. FTS de PostgreSQL y BM25 del REBT, fusión por rango recíproco. Sin vectores. Ver [knowledge-rag.md](knowledge-rag.md) |
| 6 | Agentes LLM y LangGraph | Hecho si hay `LLM_PROVIDER=claude` y clave. Sin clave no se ejecutan y no se simula respuesta. Ver [knowledge-security.md](knowledge-security.md) |
| 7 | Pruebas y seguridad completas | Parcial: `tests/test_studio.py`, `tests/test_library.py` y `tests/test_knowledge_rag.py`. No están los 25 casos del prompt original |
| 8 | Documentación y despliegue | Documentado. El despliegue es reconstruir document-service, agent-service y nginx |

## Diagnóstico

### Lo que ya existe y se reutiliza

| Pieza | Dónde | Estado real |
| --- | --- | --- |
| 12 agentes deterministas con contrato `AgentResult` | `agent-service`, `application/specialists.py` | Operativo. No se tocan sus contratos |
| Orquestador con plan, dependencias y paralelo | `application/orchestrator.py` | Operativo |
| Propuestas de cambio con aceptación humana | `workspace_routes.py`, project-service | Operativo |
| Skills como ficheros `skills/<id>/SKILL.md` | `SkillRepository` | Operativo, solo lectura. Su contenido era genérico; ver fase 3 |
| Herramientas con lista blanca | `ToolRegistry` | `project.read` y dos de escritura con aprobación |
| Índice del REBT con búsqueda BM25 y citas | `application/knowledge.py`, `knowledge/generated/` | Operativo, 948 fragmentos |
| Subida de documentos validada (tamaño, extensión, firma, EICAR) | `document-service`, `ixentia_parsers.files` | Operativo para PDF, PNG, XLSX y DOCX |
| Almacenamiento en MinIO, troceado y eventos outbox | `document-service` | Operativo |
| Columna `vector(32)` en PostgreSQL con pgvector | `document-service` | Existe, pero el embedding es un hash: **no es semántico** |
| Búsqueda en documentos | `document-service`, `search_chunks` | Subcadena literal: **no es RAG** |
| Proveedor Claude con lista blanca de host | `runtime.py` | Existe; desactivado si no hay `ANTHROPIC_API_KEY` |

### Huecos frente al prompt

- No había definiciones de agente en base de datos: los 12 estaban fijados en código.
- No había versiones ni historial de configuración, y las skills no se podían editar ni versionar.
- La biblioteca por tenant está en document-service (`library_documents`). Los documentos de un proyecto siguen aparte.
- No hay embeddings reales ni reranking semántico. La búsqueda de la fase 5 es léxica.
- La ejecución LLM está en `application/llm_agent.py` y solo corre si el servidor tiene Claude configurado. No entra en el orquestador de los 12.
- El frontend no tiene renderizador de Markdown. Se ha hecho uno propio que genera elementos de React sin HTML, así que no hace falta `dangerouslySetInnerHTML`.

### Dependencias pedidas que no están en el lockfile

| Paquete | Para qué | Problema |
| --- | --- | --- |
| Docling | Tablas de PDF | Arrastra PyTorch y descarga modelos en tiempo de ejecución (salida a internet desde el contenedor). Imagen de varios GB |
| MarkItDown | Conversión a Markdown | Opcional: PyMuPDF (ya fijado) extrae texto y tablas con `find_tables` |
| LangGraph | Flujos LLM | Solo tiene sentido cuando haya proveedor LLM configurado |
| Modelo de embeddings | Búsqueda semántica | Hay que elegir entre una API externa (clave y salida de datos) o un modelo local (dependencia y descarga) |

Decisión (16 de diciembre de 2026):

- Fase 4 con PyMuPDF (ya fijado) y `find_tables` para tablas. Sin Docling.
- Fase 5 con búsqueda léxica de PostgreSQL (FTS en español). Los vectores se dejan para más adelante; no se añade modelo de embeddings.
- Fase 6 con Claude (Anthropic). Se activa con `LLM_PROVIDER=claude` y `ANTHROPIC_API_KEY` en `.env`. LangGraph 1.3.4 está fijado en el lockfile. El trazado de LangSmith queda apagado.

## Decisiones de arquitectura

- **Gestión de agentes y skills en agent-service.** Es el dueño de los agentes. Tablas nuevas en su base de datos, sin acceso cruzado.
- **Document Intelligence en document-service, no en un servicio nuevo.** Ya valida, guarda y trocea ficheros, y tiene pgvector y outbox. Un servicio nuevo duplicaría la validación de subidas, que es lo más delicado. Se añadirá un ámbito `library` (por tenant) junto al actual `project`.
- **agent-service consulta el conocimiento por API** (`/knowledge/search` con canje de token y `aud` document-service), nunca leyendo la base de datos de otro servicio.
- **Los 12 agentes del sistema no se editan.** Se muestran con su configuración real (skills de `skills/`, herramientas, conocimiento del REBT) en solo lectura. Para variarlos se duplican en un agente nuevo, que nace en borrador.
- **No hay segunda jerarquía.** Los agentes configurables no entran en el orquestador ni en la validación a 12 hasta que exista ejecución LLM (fase 6) y se decida cómo encajan.
- **LangGraph solo para los flujos LLM nuevos.** El orquestador determinista se queda como está.

## Plan por fases

### Fase 2. Gestión de agentes (hecha)

Tablas `studio_agents`, `studio_agent_versions` y `studio_events`. Los 12 agentes del sistema se materializan por tenant al primer acceso. API bajo `/api/v1/agents/studio/`. Pantallas: dashboard, directorio, detalle con pestañas, Agent Builder.

### Fase 3. Skills y herramientas (hecha)

Tablas `studio_skills` y `studio_skill_versions`. Las skills de `skills/` aparecen como skills del sistema en solo lectura. Las del tenant se crean, versionan, comparten entre agentes y archivan. El catálogo de herramientas solo lista las que existen. La prueba de un agente del sistema ejecuta el especialista sobre una copia del PEM sin guardar nada.

Las 15 skills del sistema se reescribieron con `scripts/gen_skills.py` a partir del código de cada agente, con los criterios citados del REBT y la práctica de los seis proyectos de referencia. Antes decían «herramientas inactivas hasta la fase 4» y repetían el mismo procedimiento genérico. Skills y agentes del sistema se sincronizan con su fuente: si cambia, se crea una versión nueva y el historial se conserva.

### Fase 4. Document Intelligence (hecha)

Tablas `library_documents` y `library_chunks` en document-service, con RLS. PDF, MD, TXT y JSON; sin OCR. PyMuPDF y `find_tables`. FTS en español. Detalle en [document-ingestion.md](document-ingestion.md).

### Fase 5. RAG con citas (hecha)

Búsqueda léxica del REBT (BM25) y de la biblioteca (FTS), fusionadas por rango recíproco. Cita obligatoria. Cada agente solo busca en sus fuentes (`rebt-boe-codigo-326` o `doc.<uuid>`). La búsqueda vectorial queda fuera. Detalle en [knowledge-rag.md](knowledge-rag.md).

### Fase 6. Agentes LLM (hecha, condicionada a la clave)

Grafo LangGraph: contexto, recuperación, razonamiento y validación contra `AgentResult`. Los fragmentos van delimitados como datos. Los cambios se proponen y no se aplican. «Generar configuración con IA» devuelve un borrador sin guardarlo. Sin clave, 503 y ninguna respuesta inventada. Detalle en [knowledge-security.md](knowledge-security.md).

### Fases 7 y 8

Pruebas de los 25 casos del prompt, revisión de seguridad, despliegue y documentación (`document-ingestion.md`, `knowledge-rag.md`, `knowledge-security.md`).

## Roles

| Acción | Admin | Revisor | Ingeniero | Lector |
| --- | --- | --- | --- | --- |
| Ver agentes, skills y conocimiento | Sí | Sí | Sí | Sí |
| Probar un agente | Sí | Sí | Sí | No |
| Crear, editar, publicar, archivar y borrar | Sí | No | No | No |
