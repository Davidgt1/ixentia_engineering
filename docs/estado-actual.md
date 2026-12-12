# Estado actual

Fecha de esta nota: 11 de diciembre de 2026.

El MVP de las fases 0 a 7 está implementado y se arranca con Docker Compose. Encima hay dos incrementos locales, todavía sin commit en el momento de escribir esto:

1. Interfaz oscura de centro de mando, lecturas que el frontend necesitaba, datos de oficina de demostración y la reorganización de la aplicación alrededor de los agentes, con un departamento por agente y validación humana por proyecto.
2. La capa multiagente de `Ixentia_Engineering_Prompt_Maestro_Cursor.md`: doce agentes, PEM versionado, orquestador, propuestas de cambio, ficheros generados, búsqueda normativa con citas y el Workspace IA. Ver [workspace-ia.md](workspace-ia.md) y [phases/FASE_8.md](phases/FASE_8.md).

`docs/product/PLAN_MAESTRO.md` sigue siendo la especificación. Este archivo dice qué de esa especificación ya se puede usar.

## Qué se puede hacer en el navegador

La aplicación se abre en `https://localhost`. Solo Nginx publica puertos (80 y 443).

Tras iniciar sesión, la barra lateral tiene tres grupos. La sección no cambia la URL: el estado vive en el cliente y una recarga vuelve a pedir el acceso.

1. **General.**
   - **Command Center.** Indicadores (proyectos, proyectos validados por toda la jerarquía, trabajos de agentes por verificar, trazabilidad), tareas de agentes en curso, cambios pendientes de decisión, potencia instalada, actividad de agentes, riesgo, presupuesto, incidencias y alertas.
   - **Proyectos.** Tarjetas con el avance de validación x/12 y ficha del expediente. La primera pestaña de la ficha es "Validación".
   - **Workspace IA.** Explorador del PEM y de los ficheros, tareas y ventana de cada agente, revisión de cambios, visor de ficheros, buscador de normativa y conversación con el orquestador.
2. **Departamentos.** Doce pestañas, una por agente, ordenadas por fase: Requisitos, Normativa, Diseño eléctrico, Cálculo eléctrico, CAD unifilar, Equipos, Mediciones, Presupuesto, Documentación, QA técnico, Impacto de revisión e Ingeniero jefe. Cada una enseña el trabajo de ese departamento en el proyecto elegido y el panel donde se ejecuta el agente y una persona verifica o rechaza su trabajo.
3. **Supervisión.**
   - **Agentes IA.** Grafo de la jerarquía, matriz de estado por proyecto y agente, e historial de trabajos.

Un proyecto es válido cuando una persona con rol `admin` o `reviewer` ha verificado el trabajo de los doce agentes, en el orden de la jerarquía. Las reglas están en [agentes-y-validacion.md](agentes-y-validacion.md). El detalle visual y de código está en [frontend.md](frontend.md).

## Qué calculan los agentes

Los doce especialistas son funciones deterministas, sin LLM. Leen la instantánea del PEM y calculan intensidad de empleo, caída de tensión, protección y sección mínimas con las fórmulas de `knowledge/guides/criterios_bt.md`. Los cambios que proponen no se aplican hasta que un `admin` o `reviewer` los acepta. QA detecta protecciones por encima de la intensidad admisible del cable, protecciones por debajo de la intensidad de empleo, caídas fuera de límite y datos que faltan.

Es una estimación preliminar: la intensidad admisible es orientativa (método B, PVC) y no hay selectividad, cortocircuito ni coordinación.

## Qué está simulado

- Caneco BT, ZWCAD/AutoCAD y Menfis GO. Los ficheros que los sustituyen llevan `mock` en el nombre y en el contenido (`caneco_entrada.mock.xml`, `unifilar.mock.dwg`, `presupuesto.mock.bc3`, `menfis_importacion.mock.xml`). El DXF, el CSV de mediciones y la memoria sí son ficheros reales generados por Ixentia, marcados como `internal`.
- Los trabajos de `POST /api/v1/integrations/caneco/jobs` siguen yendo a `mock-vendor-service`, que no tiene ruta en Nginx.
- Los precios del presupuesto.
- El proveedor de lenguaje de `POST /api/v1/agents/runs`, si no hay `ANTHROPIC_API_KEY`.
- La vista 3D. La altura de cada aparato es proporcional a la potencia del circuito. No es un modelo BIM.

Un resultado mock no es un cálculo firmado, un plano de fabricante ni un BC3 certificado.

## Base de conocimiento de baja tensión

- `knowledge/guides/criterios_bt.md`: criterios de cálculo con su ITC.
- `knowledge/templates/`: plantilla de memoria técnica y checklist de expediente.
- `knowledge/regulations/fuentes.json`: registro de fuentes.
- `knowledge/evaluation/regulatory_questions.json`: preguntas para medir la búsqueda.
- `knowledge/generated/` (fuera de Git): índice del REBT por ITC y apartado, y fichas anonimizadas de los proyectos tipo. Lo genera `scripts/build_knowledge.py` desde `documentacion_pdf/`, que tampoco va a Git.

Ver [knowledge/README.md](../knowledge/README.md).

## Lecturas añadidas para la interfaz

El frontend necesitaba listar datos que antes solo se creaban. Esos GET filtran por el `tenant_id` del token:

- `GET /api/v1/projects/{id}/circuits`
- `GET /api/v1/projects/{id}/equipment`
- `GET /api/v1/projects/{id}/deliverables`
- `GET /api/v1/requirements`
- `GET /api/v1/issues`
- `GET /api/v1/changes`
- `GET /api/v1/budgets/items?project_id=`
- `GET /api/v1/agents/runs?project_id=`

Para la validación por departamentos, agent-service ganó:

- `GET /api/v1/agents/departments`
- `GET /api/v1/agents/validations?project_id=`
- `POST /api/v1/agents/validations/{project_id}/{agent_id}/review`
- El campo opcional `project_id` en `POST /api/v1/agents/runs`

Y dos tablas, `agent_validations` y `agent_reviews`, más la columna `project_id` en `agent_runs`. En Postgres, `init_db` añade esa columna con `ADD COLUMN IF NOT EXISTS` para bases ya creadas. No hay Alembic en agent-service.

La capa multiagente añadió el PEM en project-service (`/pem`, `/pem/operations`, `/pem/changes`), las orquestaciones, tareas, propuestas, ficheros y normativa en agent-service, y `GET /api/v1/integrations/connectors`. La lista completa está en [workspace-ia.md](workspace-ia.md).

Nginx ganó el bloque `location /api/v1/quality`, con el mismo límite de peticiones y las mismas cabeceras que el resto de la API. Sin esa ruta, el panel de calidad devolvía el HTML de la aplicación.

## Datos de ejemplo

`scripts/seed_office_demo.py` carga, si aún no existen, los expedientes BT-2407 y BT-2418, un estado de validación de ejemplo y, en BT-2407, secciones y protecciones en el PEM con una incoherencia a propósito para que QA la encuentre. `scripts/seed_bt_demo.py` sigue siendo la semilla descriptiva de la fase 7. Ver [datos-de-demostracion.md](datos-de-demostracion.md).

## Qué no está

- Persistencia de la sesión al recargar la página. La cookie de acceso existe, pero la interfaz decide el acceso con estado en memoria.
- Conectores reales de Caneco, ZWCAD/AutoCAD o Menfis GO, y el Local Bridge que los ejecutaría. Ver [local-bridge.md](local-bridge.md).
- LLM en los especialistas, «pedir modificaciones» en una propuesta, crear cuadros o circuitos por propuesta, editar el uso del edificio, eventos por WebSocket, exportación DOCX/PDF, búsqueda vectorial e ingestión de documentos subidos por el usuario.
- División del paquete grande del frontend. Vite avisa de un chunk principal por encima de 1 MB. Three.js ya va en un chunk aparte (`SwitchgearScene`).

## Cómo se construye el frontend

El host puede tener un Node demasiado antiguo para Vite. La imagen de Nginx usa Node 20, ejecuta `tsc --noEmit` y `vite build`, y sirve `dist`. Tras cambiar `apps/web`:

```text
docker compose up -d --build --no-deps nginx
```

`docker-compose.override.yml` monta la configuración de Nginx en el contenedor. Un cambio de `infra/nginx` se aplica reiniciando Nginx. El código de cada servicio está montado: un cambio de Python se aplica reiniciando ese servicio. El paquete compartido `packages/service_sdk` va instalado en la imagen, así que un cambio ahí exige reconstruir los servicios (`docker compose up -d --build --no-deps agent-service`, por ejemplo).
