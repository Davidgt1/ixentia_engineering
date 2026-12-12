# Fase 1

Identidad, proyectos, auditoria y frontend base.

## Estado en diciembre de 2026

El canje de token de esta fase es el que usa agent-service para leer y modificar el PEM en project-service: token de 120 s, audiencia `project-service`, mismo usuario y tenant. Los proyectos ganaron `pem_version` y los circuitos, sección y protección. Ver `docs/workspace-ia.md` y `docs/phases/FASE_8.md`.

## Checklist de SECURITY_GUIDELINES.md, seccion 9

- Endpoints nuevos: login y refresh son publicos. El resto exige JWT. El alta de usuarios exige rol `admin`. La auditoria consultable exige `admin` o `reviewer`. Un rol de solo lectura recibe 403 al crear proyectos.
- Login y alta validan con Pydantic `extra="forbid"`. La contrasena de alta exige 12 a 128 caracteres, letra y digito. `CHANGE_ME` no cumple esa regla, asi que no se crea un administrador con el valor de ejemplo.
- Usuario inexistente y contrasena erronea responden el mismo `401` y el mismo texto. El bloqueo progresivo (1, 5 y 15 minutos) tampoco cambia el mensaje.
- Las respuestas de usuario no incluyen `password_hash`. El refresh es opaco y solo se guarda su SHA-256.
- Cookies `HttpOnly; Secure; SameSite=Strict` para acceso y refresh. El CSRF no es `HttpOnly` y las peticiones con cookie que modifican estado lo comparan en tiempo constante. El refresh tambien lo exige.
- El canje solo emite `aud` de un servicio de la lista blanca, con el mismo `sub` y `tenant_id`, y rechaza un token de uso `service`.
- `project-service` filtra por `tenant_id` del token. Un identificador de otro tenant responde 404. En PostgreSQL las tablas de proyecto tienen `FORCE ROW LEVEL SECURITY`. No se aplica en `identity-service`: el login tiene que leer la membresia antes de conocer el tenant, y una politica forzosa impediria ese acceso.
- La clave privada JWT se genera en el volumen `jwt`, montado solo en `identity-service`. El resto monta la publica en `/certs/jwt.pub`. Con `ENV=prod` no se acepta la clave por variable de entorno.
- Los eventos `audit.action.recorded` se insertan en el outbox del servicio que actua. `audit-service` los consume de forma idempotente por `event_id`.

## Arranque

Hay que sustituir `BOOTSTRAP_ADMIN_PASSWORD` en `.env` por una contrasena de al menos 12 caracteres con letra y digito. Despues:

```text
docker compose up --build
```

El navegador entra por `https://localhost`.
