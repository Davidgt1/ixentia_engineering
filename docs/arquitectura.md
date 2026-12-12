# Arquitectura

Ixentia Engineering es un sistema de microservicios. Nginx es el único proceso con puertos publicados. Cada servicio de negocio tiene su base de datos, su rol de Postgres y valida el JWT aunque la llamada llegue de la red interna.

Las decisiones cerradas están en [adr/](adr/). Esta página describe cómo encajan en el código que hay hoy.

## Dibujo

```text
Navegador
    |
    | HTTPS :443 (y :80 redirige)
    v
Nginx  ---- red edge ----
    |
    | mTLS, cookie o bearer reenviados
    v
+------------------ red app ------------------+
| identity | project | document | engineering |
| budget   | quality | agent    | integration |
| audit    | notification                    |
+------------------+--------------------------+
    |                         |
    | red data                | red vendors
    v                         v
Postgres, Redis,          mock-vendor-service
RabbitMQ, MinIO           (sin ruta pública)
```

Las redes Docker son `edge`, `app`, `data` y `vendors`. Un servicio solo se une a las redes que necesita. El mock no está en `edge`.

## Servicios

| Servicio | Responsabilidad | Datos propios |
| --- | --- | --- |
| identity-service | Login, usuarios, organizaciones, firma y canje de JWT | identity_db, Redis de sesión |
| project-service | Proyectos, cuadros, circuitos, equipos, entregables | project_db |
| document-service | Documentos, extracción, trozos y búsqueda vectorial | document_db (pgvector), MinIO |
| engineering-service | Cálculos y planos registrados, export DXF | engineering_db |
| budget-service | Partidas, importación BC3 y export CSV | budget_db |
| quality-service | Requisitos, aprobaciones, incidencias, cambios, panel | quality_db |
| agent-service | Skills, ejecuciones de agentes, jerarquía de departamentos y validación humana por proyecto | agent_db, Redis |
| integration-service | Adaptadores hacia Caneco, ZWCAD y Menfis, hoy en mock | integration_db |
| audit-service | Eventos de auditoría | audit_db |
| notification-service | Avisos del tenant | notification_db |
| mock-vendor-service | Contratos REST simulados de los tres fabricantes | Sin base de negocio |
| nginx | TLS, CSP, rate limit, enrutado, estáticos del frontend | Ninguna |

Postgres, Redis, RabbitMQ y MinIO no se publican al host.

## Cómo viaja una petición

1. El navegador llama a `https://localhost/api/...` con la cookie de sesión y, si cambia estado, la cabecera `X-CSRF-Token`.
2. Nginx aplica límite de ritmo, cabeceras de seguridad y proxy común. Elige el upstream por el prefijo de la ruta. No lee el cuerpo para decidir identidad.
3. Abre mTLS hacia el servicio. Reenvía la cookie o el bearer que ya firmó identity-service.
4. El servicio valida RS256, `aud`, `iss`, `exp`, `sub` y `tenant_id`. La audiencia del navegador es `ixentia-edge`.
5. La consulta filtra por ese tenant. La respuesta usa un modelo Pydantic de salida, no el modelo ORM.
6. Si un servicio tiene que llamar a otro, pide a identity-service un canje: el token nuevo lleva el `aud` del destino y el mismo `sub` y `tenant_id`.

## Dentro de cada servicio

La plantilla es hexagonal:

- `domain`: reglas que no dependen de FastAPI ni de SQLAlchemy.
- `application`: casos de uso.
- `infrastructure`: base de datos, clientes, adaptadores.
- `presentation`: rutas, modelos de entrada y de salida.

Copiar la plantilla a un servicio nuevo no autoriza a compartir tablas ni a hacer un join entre bases.

## Validación de proyectos

La aplicación gira alrededor de doce agentes, uno por departamento de ingeniería. agent-service guarda, para cada proyecto, el estado del último trabajo de cada agente y la decisión de la persona que lo revisa. La regla de orden (qué departamento necesita a cuál) está en `agent_app/domain/validation.py` y se aplica en el servidor.

agent-service no consulta a project-service para validar. El `project_id` es un identificador opaco dentro del tenant del token: las filas de otro tenant no se ven ni se pueden revisar. Los datos de ingeniería que enseña cada departamento siguen viniendo de su servicio (project, quality, budget, document, integration).

Detalle en [agentes-y-validacion.md](agentes-y-validacion.md).

## Llamadas entre servicios: el PEM

El orquestador necesita el modelo del proyecto (PEM), que vive en project-service. agent-service no tiene credenciales propias para leerlo ni para cambiarlo:

1. Toma el token del usuario de la petición (cabecera `Authorization` o cookie de sesión).
2. Lo canjea en identity-service (`POST /api/v1/auth/token`) por un token de 120 s con audiencia `project-service`. El usuario, el tenant y el rol no cambian.
3. Llama a `https://project-service:8000` por mTLS con la CA interna, presentando su certificado de cliente.
4. project-service valida ese token como cualquier otro y aplica el rol del usuario: solo `admin` y `reviewer` pueden aplicar operaciones.

identity-service y project-service aceptan su propio nombre de servicio en `ALLOWED_HOSTS` para estas llamadas. El token del usuario no se guarda ni pasa a la ejecución en segundo plano: el orquestador lee la instantánea del PEM antes de responder 202 y trabaja sobre ella.

Detalle en [workspace-ia.md](workspace-ia.md).

## Gateway

El mapa de rutas está en `infra/nginx/nginx.conf`. Cada `location` incluye `security_headers.conf` y `proxy_common.conf`. El login tiene un límite más estricto que el resto de la API.

No hay ruta hacia `/mock/`. Quien habla con el mock es `integration-service`.

El HTML, el CSS y el JavaScript de la interfaz se copian a la imagen de Nginx en el build (`infra/docker/Dockerfile.nginx`). No hay CDN.

## Arranque local

`docker-compose.yml` define el sistema. `docker-compose.override.yml` monta código Python y la configuración de Nginx para no reconstruir por cada cambio de backend. El frontend sí exige reconstruir Nginx. Ver [estado-actual.md](estado-actual.md).

Los secretos salen de `.env`, copiado de `.env.example`. Los valores de ejemplo son `CHANGE_ME`. Una contraseña de administrador `CHANGE_ME` no crea el usuario.
