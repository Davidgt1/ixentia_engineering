# Fase 4

Caneco mock, calculos no validados y requisitos.

## Estado en diciembre de 2026

`POST /api/v1/integrations/caneco/jobs` sigue yendo al mock y su resultado no es un cálculo validado. El agente de cálculo, además, estima sección y caída sobre el PEM y escribe `caneco_entrada.mock.xml`, marcado como mock. Ver `docs/workspace-ia.md`.

## Checklist de SECURITY_GUIDELINES.md, seccion 9

- `CanecoBTAdapter` solo trabaja en modo MOCK. Ignora resultados que el cliente intente colar: el esquema los rechaza con 422.
- Una URL de callback pasa por el control SSRF. El host de metadatos responde 422.
- Un `CalculationRun` queda con `provider_mode=MOCK` e `is_engineering_validated=false`. Si falta potencia, longitud o tension, el estado es `incomplete`.
- Otro tenant recibe 404. Sin token, 401. Un ingeniero no aprueba: solo `admin` o `reviewer`.
- La respuesta no incluye campos internos.

## Arranque

```text
docker compose up --build integration-service engineering-service quality-service
```
