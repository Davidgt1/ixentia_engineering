# Ixentia Engineering

Plataforma de microservicios para el flujo de un proyecto electrico de baja tension. Doce agentes trabajan sobre el modelo del proyecto, proponen cambios y una persona los acepta y valida. Caneco, ZWCAD/AutoCAD y Menfis GO se sustituyen por ficheros mock marcados como tales. Un resultado mock no es una validacion electrica ni un BC3 certificado.

## Requisitos

- Docker con Compose.
- Python 3.12 para los tests locales. En este equipo tambien funciona 3.13.

## Arranque

```text
copy .env.example .env
```

En `.env`, cambia `BOOTSTRAP_ADMIN_PASSWORD`. Tiene que tener al menos 12 caracteres, una letra y un digito. `CHANGE_ME` no crea el administrador.

```text
docker compose up --build
```

El navegador entra por `https://localhost`. Solo se publican los puertos 80 y 443. El certificado es de la CA interna del volumen `tls`, asi que el navegador avisara hasta que confies en ella.

Sin `ANTHROPIC_API_KEY`, `POST /api/v1/agents/runs` usa el proveedor mock. Los doce especialistas del orquestador (Workspace IA) son deterministas y no necesitan clave.

La busqueda normativa necesita el indice local del REBT. Con los PDF en `documentacion_pdf/` (fuera de Git):

```text
.\.venv\Scripts\python.exe scripts\build_knowledge.py
```

Sin indice, el agente de normativa avisa de que no tiene fuentes.

## Tests

```text
python -m pip install --require-hashes -r requirements.lock
python -m pip install --no-build-isolation --no-deps packages/auth_client packages/observability packages/service_sdk packages/engineering_models packages/document_parsers
pytest
```

El recorrido de los 18 pasos del proyecto BT demo esta en `tests/test_e2e_flow.py` y usa las mismas rutas que Nginx publica.

## Documentacion

Indice: `docs/README.md`.

- `docs/estado-actual.md`: que esta construido ahora
- `docs/agentes-y-validacion.md`: los doce departamentos-agente y la validacion humana de cada proyecto
- `docs/workspace-ia.md`: orquestador, PEM versionado, propuestas de cambio, ficheros generados y normativa con citas
- `docs/local-bridge.md`: diseno, no implementado, del puente a Caneco, CAD y Menfis
- `knowledge/README.md`: base de conocimiento de baja tension
- `docs/arquitectura.md`, `docs/estructura-del-repositorio.md`
- `docs/frontend.md`: pantallas y estilos
- `docs/ciberseguridad.md`: controles aplicados; la norma es `SECURITY_GUIDELINES.md`
- `docs/datos-de-demostracion.md`
- `docs/product/PLAN_MAESTRO.md`, `docs/phases/`, `docs/adr/`

La URL y la contrasena de este equipo no van en el repositorio. Estan en `.env`. `ACCESO_LOCAL.txt`, si existe, esta ignorado por Git.
