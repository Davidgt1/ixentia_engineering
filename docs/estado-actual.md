# Estado actual

Fecha de esta nota: 17 de diciembre de 2026.

El MVP de las fases 0 a 7 está implementado y se arranca con Docker Compose. Encima hay tres incrementos:

1. Interfaz oscura de centro de mando, lecturas que el frontend necesitaba, datos de oficina de demostración y la reorganización de la aplicación alrededor de los agentes, con un departamento por agente y validación humana por proyecto.
2. La capa multiagente de `Ixentia_Engineering_Prompt_Maestro_Cursor.md`: doce agentes, PEM versionado, orquestador, propuestas de cambio, ficheros generados, búsqueda normativa con citas y el Workspace IA. Ver [workspace-ia.md](workspace-ia.md) y [phases/FASE_8.md](phases/FASE_8.md).
3. Knowledge Studio, fases 1 a 6: gestión de agentes y skills, biblioteca de documentos (PDF, Markdown, TXT y JSON, sin OCR), búsqueda con citas (REBT más biblioteca, sin vectores) y agentes LLM con LangGraph cuando el servidor tiene Claude configurado. Ver [knowledge-studio.md](knowledge-studio.md).

`docs/product/PLAN_MAESTRO.md` sigue siendo la especificación. Este archivo dice qué de esa especificación ya se puede usar.

## Qué se puede hacer en el navegador

La aplicación se abre en `https://localhost`. Solo Nginx publica puertos (80 y 443).

Tras iniciar sesión, la barra lateral tiene el expediente, la supervisión y la cuenta. La sección no cambia la URL. Al recargar, la interfaz pregunta `GET /api/v1/auth/me` y, si el acceso ha caducado, renueva la sesión con la cookie de refresco. La barra se pliega a una columna de iconos; el estado queda en `sessionStorage` (`ixentia.nav-open`).

1. **General.**
   - **Command Center.** Indicadores (proyectos, proyectos validados por toda la jerarquía, trabajos de agentes por verificar, trazabilidad), tareas de agentes en curso, cambios pendientes de decisión, potencia instalada, actividad de agentes, riesgo, presupuesto, incidencias y alertas.
   - **Proyectos.** Tarjetas del workspace activo. La primera pestaña de la ficha es "Validación". **Nuevo proyecto** crea un tenant nuevo (`POST /api/v1/auth/workspaces`), abre esa sesión y, ya dentro, crea el expediente vacío. Los proyectos de demostración siguen en el workspace original.
   - **Workspace IA.** Dos zonas a la altura de la pantalla. A la izquierda, `proyecto.md` en vista previa: se reescribe cuando cambian el PEM, las propuestas o los ficheros. A la derecha, el asistente. Si faltan premisas, pregunta la siguiente en el chat, con botones, aunque el cuadro ya exista, y no llama a OpenAI. En un expediente sin circuitos, cuando están, lanza a los doce agentes. El detalle está en [workspace-ia.md](workspace-ia.md). Tareas, cambios, ficheros y normativa se consultan en los departamentos.
2. **Expediente.** Siete partes: Memoria, Normativa, Cálculos, Alumbrado, Planos, Presupuesto y Revisión. Cada una enseña solo su trozo de `proyecto.md`, el asistente para pedir cambios y un botón para aceptar el trabajo de esa parte. El punto de la barra dice si no ha empezado, está trabajando, espera aprobación o está en orden. La supervisión muestra el conjunto y no ejecuta nada. El estudio de seguridad y salud, el pliego, el estudio lumínico y el VEEI no se redactan.
3. **Supervisión.**
   - **Agentes IA.** Los siete apartados del expediente, en solo lectura: grafo, matriz por proyecto y historial. No se lanza ni se acepta nada.
4. **Perfil.** Nombre, usuario (correo), contraseña y workspaces. Crear y renombrar un workspace exige rol `admin` o `engineer`. Cambiar el perfil o la contraseña exige la contraseña actual. Las pantallas de Knowledge Studio ya no están en la aplicación.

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
- `knowledge/guides/patrones_proyectos_tipo.md`: patrones por familia de instalación. Solo pública concurrencia está rellenada, con los seis proyectos de referencia, el índice de la memoria y las premisas para empezar un expediente. El resto de familias queda reservado: no tienen premisas y no se usa la lista de pública concurrencia en su lugar.
- `knowledge/generated/` (fuera de Git): índice del REBT por ITC y apartado (948 fragmentos) y fichas anonimizadas de los seis proyectos. Lo genera `scripts/build_knowledge.py` desde `REGLAMENTOS/` y `PROYECTOS/`, que tampoco van a Git.
- `skills/<id>/SKILL.md`: procedimiento de cada agente con sus criterios y citas comprobadas. Lo genera `scripts/gen_skills.py`.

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

- Conectores reales de Caneco, ZWCAD/AutoCAD o Menfis GO, y el Local Bridge que los ejecutaría. Ver [local-bridge.md](local-bridge.md).
- LLM en los doce especialistas del orquestador. Siguen siendo deterministas. Knowledge Studio usa Claude si `LLM_PROVIDER=claude` y hay clave. El chat del Workspace, cuando el expediente ya tiene circuitos, usa OpenAI si `OPENAI_API_KEY` está en el servicio; sin clave responde 503 y no simula la respuesta. La recogida de premisas de un expediente vacío no llama al modelo.
- Premisas de arranque para familias que no sean pública concurrencia. Cada familia tendrá las suyas. Hoy solo está escrita esa, en `knowledge/guides/patrones_proyectos_tipo.md`.
- «Pedir modificaciones» en una propuesta, crear o mover cuadros por propuesta (el alta inicial sale de las premisas, no de una propuesta), editar el uso del edificio desde un formulario, eventos por WebSocket, exportación DOCX/PDF y búsqueda vectorial.
- OCR. Un PDF escaneado queda parcial. La biblioteca no ingiere CTE, RITE ni UNE: solo lo que sube cada organización.
- RLS de PostgreSQL en agent-service. Filtra por tenant en cada consulta, pero no tiene la segunda barrera que sí tiene project-service.
- División del paquete grande del frontend. Vite avisa de un chunk principal por encima de 1 MB. Three.js ya va en un chunk aparte (`SwitchgearScene`).

## Cómo se construye el frontend

El host puede tener un Node demasiado antiguo para Vite. La imagen de Nginx usa Node 20, ejecuta `tsc --noEmit` y `vite build`, y sirve `dist`. Tras cambiar `apps/web`:

```text
docker compose up -d --build --no-deps nginx
```

`docker-compose.override.yml` monta la configuración de Nginx en el contenedor. Un cambio de `infra/nginx` se aplica reiniciando Nginx. El código de cada servicio está montado: un cambio de Python se aplica reiniciando ese servicio. El paquete compartido `packages/service_sdk` va instalado en la imagen, así que un cambio ahí exige reconstruir los servicios (`docker compose up -d --build --no-deps agent-service`, por ejemplo).
