# Fase 4

Caneco mock, calculos no validados y requisitos.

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
