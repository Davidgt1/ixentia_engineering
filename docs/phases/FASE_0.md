# Fase 0

Plataforma de microservicios, gateway Nginx y contratos mock. Sin logica de negocio todavia.

## Checklist de SECURITY_GUIDELINES.md, seccion 9

- Endpoints nuevos: `/health/live` es publico a proposito. El resto de rutas del mock exige JWT con `aud` del servicio. Los esqueletos no exponen datos.
- Entradas del mock validadas con Pydantic `extra="forbid"` y limites.
- Las respuestas mock declaran `mock`, `provider_mode` y el aviso de no validez. No hay `password_hash`.
- No hay SQL en esta fase.
- No hay `eval`, `pickle`, `shell=True`, `yaml.load` ni HTML dinamico. El BC3 y el OpenAPI se leen con `yaml.safe_load`.
- No hay secretos en el codigo ni en las imagenes. `.env.example` usa `CHANGE_ME`. Las claves TLS se generan en un volumen no versionado. `ca.key` queda en modo 600. Las claves de servicio del volumen quedan legibles dentro de la red de Compose porque los usuarios de Nginx, Redis, Postgres y MinIO no comparten grupo; no se copian al repositorio.
- El cliente HTTP compartido exige timeout, lista de hosts y bloquea metadatos y direcciones privadas.
- Los errores no controlados responden `Error interno`.
- `requirements.lock` fija hashes. Los paquetes locales se instalan con `--no-deps` despues, porque no existen en PyPI.
- Nginx incluye HSTS, CSP sin `unsafe-inline`, `nosniff`, Referrer-Policy y rate limit de login y API.
- Los logs JSON no incluyen el token. El formateador no vuelca cabeceras.
- Tests de la seccion 8 cubiertos en el mock: sin token 401, audiencia incorrecta 401, campo extra 422. El aislamiento entre tenants llega con la fase 1.

## Arranque

```text
copy .env.example .env
docker compose up --build
```

Solo Nginx publica los puertos 80 y 443 del host. El mock no tiene ruta en el gateway.

Los scripts de shell se guardan con fin de linea LF (`.gitattributes`). MinIO usa la imagen local `minio/minio:latest` con `pull_policy: missing` porque Docker Hub rechaza el tag fechado. `rabbitmqctl` se ejecuta con `su-exec rabbitmq`: si corre como root reescribe `.erlang.cookie` y el nodo no arranca.

## Estado en diciembre de 2026

Esta fase sigue siendo la base: solo Nginx publica puertos y el mock no tiene ruta. Encima están doce departamentos, el PEM versionado y el Workspace IA. Ver `docs/estado-actual.md`, `docs/workspace-ia.md` y `docs/phases/FASE_8.md`.
