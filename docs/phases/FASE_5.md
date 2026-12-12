# Fase 5

Planos y unifilar mock.

## Estado en diciembre de 2026

El unifilar de la interfaz sigue siendo el diagrama de React Flow. El agente de CAD genera además un DXF real desde el PEM y un `unifilar.mock.dwg` que no es un fichero de AutoCAD. Ver `docs/workspace-ia.md`.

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
