# Ciberseguridad de la aplicación

La norma completa es `SECURITY_GUIDELINES.md` (OWASP Top 10:2025 y ASVS nivel 2). Esta página dice dónde está aplicado cada control en Ixentia Engineering. No rebaja ninguno.

## Superficie publicada

Solo Nginx escucha en el host, en 80 y 443. Postgres, Redis, RabbitMQ, MinIO y todos los servicios de aplicación no publican puertos. El mock de fabricantes no tiene `location` en `infra/nginx/nginx.conf`. `tests/test_topology.py` lo comprueba.

La red Docker no se trata como zona de confianza. Cada servicio valida el token.

## Identidad

- Firma RS256. Identity-service guarda la clave privada. El resto solo tiene la pública.
- El navegador recibe el access token en cookie `HttpOnly; Secure; SameSite=Strict`, con audiencia `ixentia-edge`, 15 minutos y ruta `/`.
- El refresh es opaco, de un solo uso, `HttpOnly; Secure; SameSite=Strict`, 7 días y ruta `/api/v1/auth`.
- La cookie `csrf_token` es legible para el JavaScript, `Secure; SameSite=Strict`, 7 días y ruta `/`. Así una recarga puede renovar el acceso cuando el access token ya ha caducado. Las peticiones que cambian estado exigen la cabecera `X-CSRF-Token` con el mismo valor.
- Al abrir la aplicación, el cliente llama a `GET /api/v1/auth/me`. Si recibe 401, `lib/api.ts` intenta un refresco y reintenta una vez. No guarda el JWT en `localStorage`.
- Cada proyecto nuevo es una organización distinta. `POST /api/v1/auth/workspaces` la crea para el usuario del token y copia su rol; no acepta un `tenant_id` en el cuerpo. `POST /api/v1/auth/workspaces/{id}/open` cambia las cookies solo si ese usuario es miembro. Un identificador ajeno responde 404. El login vuelve al workspace más antiguo.
- El cuerpo del login no dice quién es el usuario. Lo dice el token, con `sub` y `tenant_id`.
- Cada lectura y escritura filtra por ese tenant. Los tests de fase comprueban que otro tenant recibe lista vacía o 404.
- Contraseñas con Argon2id. `CHANGE_ME` no crea el administrador. Mínimo 12 caracteres, con letra y dígito.
- Errores de acceso genéricos, también en el formulario ("Credenciales no válidas").

El canje entre servicios está descrito en [adr/0004-tokens.md](adr/0004-tokens.md). Con `ENV=prod` la clave privada no puede llegar por variable de entorno.

## Transporte

Nginx termina TLS con el cliente y abre mTLS hacia el upstream. Ver [adr/0003-mtls.md](adr/0003-mtls.md). El certificado de la CA interna vive en el volumen `tls`. El navegador avisa hasta que esa CA se confía en el equipo. No se desactiva la verificación para "que arranque" en los servicios.

El script `scripts/seed_office_demo.py` corre en el host. La CA local no trae la extensión de uso de clave, y Python 3.13 la rechaza en modo estricto. El script quita solo `VERIFY_X509_STRICT` y sigue verificando la CA. No imprime tokens ni la contraseña.

## Nginx

Cada ruta de API incluye:

- `security_headers.conf`: cabeceras de seguridad y CSP (`default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'`).
- `proxy_common.conf`: tiempos de espera y cabeceras de proxy acotadas.
- `limit_req`. El login usa una zona más estricta (`burst=3`).

No se añade `'unsafe-inline'` ni `'unsafe-eval'` para el frontend. La fuente y los gráficos van en el propio origen.

## Datos

- Una base y un rol por servicio. Ver [adr/0002-una-base-por-servicio.md](adr/0002-una-base-por-servicio.md).
- Consultas por SQLAlchemy, parametrizadas.
- Modelos Pydantic de entrada y de salida separados, `extra="forbid"`, y `response_model` en las rutas. No se devuelve el ORM.
- Los documentos se guardan en MinIO. document-service no ejecuta el fichero. La extensión `vector` se crea en el init de Postgres, no con el rol limitado de la aplicación en caliente.
- Los niveles de impacto de un cambio los calcula el servidor.

## Frontend

- Sin `dangerouslySetInnerHTML`, `eval` o `new Function`.
- El JWT no se escribe en `localStorage`, en la URL ni en variables `VITE_*`.
- El canvas de la landing no recibe datos del usuario.
- Three.js y React Flow se cargan desde el bundle propio.
- Los mocks se etiquetan en pantalla ("Resultado no validado", badge mock, aviso técnico en la barra lateral).

## Agentes

Sin clave de Anthropic se usa `MockLLMProvider`. Los especialistas del orquestador son deterministas y no llaman a ningún LLM. La salida queda pendiente de aprobación. Un agente no firma un proyecto ni marca un cálculo como validado. Las skills son Markdown de instrucciones, leídas de un montaje de solo lectura.

La validación de departamentos sigue estas reglas (ver [agentes-y-validacion.md](agentes-y-validacion.md)):

- Solo los roles `admin` y `reviewer`, leídos del JWT, verifican o rechazan. Un `engineer` recibe 403. Ocultar el botón en la interfaz no es el control; el control está en el servidor.
- El orden de la jerarquía lo impone el servidor. Verificar un departamento con requisitos previos sin verificar devuelve 409, aunque la petición se haga a mano.
- La identidad de quien revisa sale del `sub` del token, no del cuerpo. `ReviewIn` solo acepta `decision` (`approved` o `rejected`) y un comentario de hasta 500 caracteres, con `extra="forbid"`.
- Consultas filtradas por `tenant_id`. La validación de otro tenant responde 404, como si no existiera.
- Cada decisión queda en `agent_reviews`, tabla que no se edita. El log `agent.review` guarda departamento y decisión, no el comentario.
- Los errores al cliente son genéricos ("Prohibido", "No encontrado", "Conflicto").
- agent-service no comprueba en project-service que el `project_id` exista al validar. Un usuario podría crear validaciones para un UUID inventado dentro de su propio tenant; no afecta a otros tenants ni a los datos de proyecto.

### Orquestador, PEM y propuestas

Ver [workspace-ia.md](workspace-ia.md).

- Los agentes no escriben en el PEM. Proponen; un `admin` o `reviewer` acepta, y project-service vuelve a comprobar el rol y la versión (`base_version`). Un cambio concurrente da 409 y la propuesta no se aplica.
- agent-service no tiene credenciales propias sobre el PEM. Canjea el token del usuario en identity-service por uno de 120 s con audiencia `project-service` y llama por mTLS. El token no se guarda ni llega a la ejecución en segundo plano.
- Las operaciones son una lista cerrada con valores normalizados de sección y protección. Cada una queda en `pem_changes` (con RLS) con actor, propuesta, antes y después.
- Límites: 20 tareas por orquestación, 3 orquestaciones activas por tenant (429), 30 s por tarea, 2 intentos y 2 MB por fichero.
- Los ficheros generados se descargan como adjunto con nombre saneado, `nosniff` y `no-store`. La interfaz los pinta como texto. El XML se genera con `ElementTree` y no se parsea.
- El texto del REBT y de los proyectos tipo es un dato que se cita. Nunca se trata como instrucción. Los PDF y el índice derivado no van a Git ni a las imágenes: el índice se monta en solo lectura.
- `ServiceClient` presenta el certificado de cliente con un `SSLContext` propio porque httpx 0.29 lo ignoraba con `cert=`. Pedir `verify=False` con certificado de cliente lanza un error.

## Secretos

No van en código, en imágenes, en logs ni en esta carpeta `docs/`. Los de local están en `.env`. `ACCESO_LOCAL.txt`, si se genera, está en `.gitignore` porque repite la contraseña de demostración.

## Qué vigilar al cambiar la aplicación

La checklist de la sección 9 de `SECURITY_GUIDELINES.md` se recorre al cerrar un cambio. En la práctica, un endpoint nuevo necesita autenticación, autorización por objeto, modelos de entrada y salida, filtro de tenant, prueba de otro tenant, y una `location` en Nginx con las mismas cabeceras y el mismo límite. Un paquete nuevo de frontend tiene que existir, estar mantenido y quedar fijado en `apps/web/package-lock.json`.
