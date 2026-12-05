# Ixentia Engineering

Plataforma de microservicios para el flujo de un proyecto electrico de baja tension. La primera version usa adaptadores mock de Caneco, ZWCAD y Menfis GO. Un resultado mock no es una validacion electrica ni un BC3 certificado.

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

Sin `ANTHROPIC_API_KEY` los agentes usan el proveedor mock.

## Tests

```text
python -m pip install --require-hashes -r requirements.lock
python -m pip install --no-build-isolation --no-deps packages/auth_client packages/observability packages/service_sdk packages/engineering_models packages/document_parsers
pytest
```

El recorrido de los 18 pasos del proyecto BT demo esta en `tests/test_e2e_flow.py` y usa las mismas rutas que Nginx publica.

## Documentacion

- `docs/product/PLAN_MAESTRO.md`
- `SECURITY_GUIDELINES.md`
- `docs/phases/`
- `docs/adr/`
