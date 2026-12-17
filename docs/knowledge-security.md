# Seguridad del conocimiento y de los agentes LLM (fase 6)

Los documentos recuperados y lo que escribe el usuario son datos. No son instrucciones del sistema.

## Acceso

- Cada endpoint de la biblioteca y de Knowledge Studio exige JWT RS256 con la audiencia del servicio. El tenant y el rol salen del token.
- Leer la biblioteca y buscar: cualquier rol de la organización. Subir, reprocesar, archivar y borrar: solo `admin`.
- Las peticiones que cambian estado y van con cookie llevan `X-CSRF-Token`. La cookie de sesión es `HttpOnly; Secure; SameSite=Strict`.
- La biblioteca tiene RLS forzado en PostgreSQL. agent-service sigue filtrando por `tenant_id` en cada consulta y **no** tiene RLS. Es el hueco ya documentado en [estado-actual.md](estado-actual.md).
- agent-service habla con document-service y project-service con canje de token (audiencia del destino, 120 s) y mTLS. `ServiceClient` solo acepta el host previsto.

## Modelo

- Knowledge Studio sigue con Anthropic, host `api.anthropic.com`, sin redirecciones. La clave está en `ANTHROPIC_API_KEY` y no se registra ni se devuelve. Sin `LLM_PROVIDER=claude` y sin clave, la prueba y la generación responden 503. No hay respuesta simulada.
- El chat del Workspace, cuando el expediente ya tiene circuitos, usa OpenAI, host `api.openai.com`, sin redirecciones y con 60 s de tope. La clave está en `OPENAI_API_KEY`, solo en el servicio. El selector ofrece los modelos de Codex; uno que la cuenta no tenga responde error genérico. Sin clave, esa conversación responde 503 y no se simula. Nginx deja 90 s a `POST /api/v1/agents/workspace/chat`.
- Si faltan premisas, el mismo endpoint no llama a OpenAI, aunque el cuadro ya exista. Pregunta la siguiente, la valida y la guarda en project-service. Con circuitos ya creados no vuelve a crear el cuadro. El texto del usuario es un dato. El registro no escribe el titular ni el catastro; el evento de auditoría solo dice que se aplicaron las premisas. Las familias sin lista no se rellenan con esta.
- El modelo del agente tiene que estar en el catálogo del servidor.
- LangSmith queda apagado (`LANGSMITH_TRACING=false`).
- Como mucho dos pruebas con modelo a la vez. Nginx deja 180 s a `POST .../test` y 120 s a `POST .../generate`; el resto de la API sigue en 30 s.

## Lo que el modelo puede y no puede hacer

El grafo (`application/llm_agent.py`, LangGraph) es contexto, recuperación, razonamiento y validación. No escribe en el PEM.

- El PEM, los cálculos y los fragmentos van entre etiquetas (`datos_proyecto`, `calculos`, `fragmento`). El sistema dice que eso son datos. Si un fragmento pide cambiar el comportamiento, se ignora.
- La salida tiene que ser JSON. Si no valida, se reintenta una vez. Si vuelve a fallar, el resultado es `failed`.
- Una cita que no apunta a un fragmento recuperado en esa ejecución se descarta y se avisa.
- Un cambio solo se propone si el agente tiene `project.propose_change`, el circuito existe en el PEM y el valor está en el catálogo de secciones o protecciones. No se aplica.
- La prueba no crea orquestaciones ni propuestas. Devuelve `persisted: false`.
- «Generar configuración con IA» devuelve un borrador. Skills, herramientas y fuentes que no existan se quitan. No se guarda hasta que un administrador lo cree.
- Los doce agentes del sistema no pasan por este grafo. Su prueba sigue siendo la función determinista.
- Un agente configurable no entra en el orquestador ni en la validación a 12.

## Errores y registros

Al cliente: «No autorizado», «Prohibido», «No encontrado», «Conflicto», «Datos no validos», «Servicio no disponible». Sin trazas ni fragmentos de la clave. El registro de una prueba anota tenant, agente y número de tokens, no el prompt ni la clave.
