# Fase 5

Planos y unifilar mock.

## Checklist de SECURITY_GUIDELINES.md, seccion 9

- El DXF es sintetico y lleva la marca `MOCK ONLY`.
- `electrically_valid` se guarda y se responde siempre como falso. La cabecera de descarga es `X-Electrically-Valid: false`.
- Un plano de otro tenant responde 404.
- El adaptador ZWCAD no llama a un escritorio real. No hay ruta al mock por Nginx.
- Falta una capa obligatoria `UNIFILAR` y la peticion responde 422.

## Arranque

```text
docker compose up --build engineering-service integration-service
```
