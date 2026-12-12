# Fase 6

Presupuestos y Menfis GO mock.

## Estado en diciembre de 2026

Las partidas del expediente siguen en budget-service. El agente de presupuesto genera un BC3 y un XML de importación a Menfis con precios mock, marcados como tales. Ver `docs/workspace-ia.md`.

## Checklist de SECURITY_GUIDELINES.md, seccion 9

- Una partida cuyo importe no coincide con cantidad por precio responde 422.
- El BC3 se lee con el parser propio. `full_validation` queda en falso: no es una certificacion FIEBDC.
- El CSV exportado solo incluye partidas del tenant del token.
- Un rol `viewer` no crea partidas.
- El adaptador Menfis marca `mock: true`.

## Arranque

```text
docker compose up --build budget-service integration-service
```
