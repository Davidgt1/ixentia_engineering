# Estructura del repositorio

```text
ixentia electric/
  apps/                  un directorio por servicio y el frontend
  packages/              librerías Python compartidas, instaladas en los servicios
  infra/                 Nginx, Dockerfiles, Postgres init, TLS
  skills/                SKILL.md de los agentes, montadas en agent-service
  knowledge/             base de conocimiento de baja tensión, montada en agent-service
  documentacion_pdf/     REBT y proyectos tipo en PDF (local, fuera de Git)
  scripts/               semillas y generadores; no forman parte de la imagen
  tests/                 pytest de contrato, topología, fases y recorrido e2e
  docs/                  esta documentación
  SECURITY_GUIDELINES.md norma de seguridad
  docker-compose.yml
  docker-compose.override.yml
  .env.example           plantilla sin secretos reales
```

## `apps/`

Cada servicio Python sigue el mismo esqueleto: `*_app/domain`, `application`, `infrastructure`, `presentation`, más su Dockerfile de runtime no root.

| Directorio | Proceso |
| --- | --- |
| `apps/identity-service` | Identidad |
| `apps/project-service` | Proyectos |
| `apps/document-service` | Documentos |
| `apps/engineering-service` | Cálculo y planos registrados |
| `apps/budget-service` | Presupuesto |
| `apps/quality-service` | Calidad |
| `apps/agent-service` | Agentes |
| `apps/integration-service` | Conectores de fabricante |
| `apps/audit-service` | Auditoría |
| `apps/notification-service` | Avisos |
| `apps/mock-vendor-service` | APIs simuladas |
| `apps/web` | React + Vite + TypeScript |

`apps/web/src` se parte así:

| Ruta | Contenido |
| --- | --- |
| `pages/` | Login, Dashboard, Projects, ProjectDetail, Workspace (Workspace IA), Department (una página que sirve a los doce departamentos), Agents (supervisión) y Budget (reutilizada en el departamento de Presupuesto) |
| `components/EngineeringPanels.tsx` | Tareas, revisión de propuestas, citas, buscador de normativa, lista y visor de ficheros, tabla de circuitos del PEM y estado de conectores |
| `components/ui/` | Botón, tarjeta, etiqueta y barra de progreso |
| `components/AgentPanel.tsx` | Ejecutar el agente de un departamento y verificar o rechazar su trabajo |
| `components/ValidationChain.tsx` | Punto de estado y cadena de departamentos por fase |
| `components/ProjectSections.tsx` | Tablas de equipos, requisitos, incidencias, cambios y documentos |
| `components/` | Además: Layout, unifilar, escena 3D, gráficos, fondo eléctrico, estado |
| `lib/departments.ts` | Los doce departamentos, sus dependencias y la vista de cada estado |
| `lib/api.ts` | Cliente HTTP y tipos de respuesta |
| `lib/queries.ts` | Consultas de React Query |
| `lib/format.ts` | Importes, kilovatios, nombres de agentes, riesgo |
| `lib/schemas.ts` | Zod del formulario de acceso |

`App.tsx` no usa el enrutador del navegador. Elige la página con el estado `section` (Command Center, Proyectos, Workspace IA, Agentes IA o el id de un departamento), el proyecto abierto en la ficha y el proyecto activo.

En `apps/agent-service`, la jerarquía de departamentos y sus reglas están en `agent_app/domain/validation.py`, sin dependencias de FastAPI ni de la base. Las tablas `agent_runs`, `agent_validations` y `agent_reviews` están en `agent_app/infrastructure/models.py`. Ver [agentes-y-validacion.md](agentes-y-validacion.md).

La capa multiagente de agent-service se reparte así:

| Ruta | Contenido |
| --- | --- |
| `domain/contracts.py` | Estados de tarea y propuesta, operaciones y el contrato `AgentResult` |
| `application/electrical.py` | Fórmulas de baja tensión |
| `application/knowledge.py` | Índice BM25 del REBT y citas |
| `application/artifacts.py` | Generadores de XML, DXF, DWG mock, CSV, BC3 y memoria |
| `application/specialists.py` | Los doce especialistas |
| `application/pem_client.py` | Canje de token y cliente mTLS de project-service |
| `application/orchestrator.py` | Plan, ejecución por niveles, límites y cancelación |
| `application/records.py` | Registro de ejecuciones e invalidación compartidos con las rutas antiguas |
| `presentation/workspace_routes.py` | API de orquestaciones, tareas, propuestas, ficheros, normativa y catálogo |

Las tablas nuevas son `orchestrations`, `agent_tasks`, `change_proposals` y `agent_artifacts`. En project-service, el PEM añade columnas a `projects` y `circuits` y la tabla `pem_changes`. Ver [workspace-ia.md](workspace-ia.md).

## `packages/`

| Paquete | Uso |
| --- | --- |
| `auth_client` | Validación del JWT en cada servicio |
| `observability` | Logs sin secretos |
| `service_sdk` | Utilidades comunes de servicio |
| `engineering_models` | Modelos de ingeniería compartidos |
| `document_parsers` | Lectura de documentos, sin ejecutar su contenido |

Se instalan desde el árbol del repositorio. No se publican en un índice.

## `infra/`

| Ruta | Uso |
| --- | --- |
| `infra/nginx/nginx.conf` | Rutas, TLS, límites |
| `infra/nginx/security_headers.conf` | HSTS, CSP, nosniff, frame denial |
| `infra/nginx/proxy_common.conf` | Timeouts y cabeceras de proxy |
| `infra/docker/Dockerfile.nginx` | Build del frontend y runtime de Nginx |
| `infra/postgres/init/01-databases.sh` | Una base por servicio y la extensión `vector` en document_db |

## `skills/`

Un directorio por skill, con `SKILL.md`. agent-service las lee desde `SKILLS_ROOT` (`/skills` en Compose). Diez de los doce departamentos tienen la skill con su mismo id. Normativa usa `electrical-standards` y Equipos usa `procurement`. El resto (Caneco, ZWCAD, Menfis GO) son de apoyo.

## `knowledge/`

Guías, plantillas, registro de fuentes y preguntas de evaluación de baja tensión, versionados. `knowledge/generated/` (índice del REBT y fichas de proyectos tipo) lo crea `scripts/build_knowledge.py` y no se versiona. Ver [knowledge/README.md](../knowledge/README.md). No contienen normas completas con copyright.

## `tests/`

`tests/test_topology.py` comprueba que Nginx no publica el mock y que las rutas esperadas existen, incluida `/api/v1/quality`.

`tests/test_phase1_security.py` y los de fases posteriores cubren aislamiento de tenant, cookies y rechazos. `tests/test_agents.py` cubre la jerarquía de validación: orden de verificación, rol revisor, invalidación de los departamentos posteriores, otro tenant y campos extra. `tests/test_e2e_flow.py` recorre el flujo de demostración por las mismas rutas que publica Nginx. `tests/test_workspace.py` cubre contratos, orquestador, QA, propuestas, ficheros y normativa, y `tests/test_pem.py` el PEM versionado.

## Qué no se versiona

`.env`, `ACCESO_LOCAL.txt`, `PANTALLAS.md`, `documentacion_pdf/`, `knowledge/generated/`, certificados, `node_modules`, `apps/web/dist` y los volúmenes de Docker. La plantilla de entorno es `.env.example`.
