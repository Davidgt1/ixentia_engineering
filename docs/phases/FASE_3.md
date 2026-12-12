# Fase 3

Agentes, skills y proveedor mock.

## Estado en diciembre de 2026

`POST /api/v1/agents/runs` sigue usando el proveedor mock si no hay clave. El trabajo de los doce departamentos sale ahora de especialistas deterministas, lanzados por el orquestador, que no llaman a ningún modelo de lenguaje. Ver `docs/agentes-y-validacion.md` y `docs/workspace-ia.md`.

## Checklist de SECURITY_GUIDELINES.md, seccion 9

- `MockLLMProvider` es el proveedor por defecto. `ClaudeProvider` solo llama a `api.anthropic.com`, con timeout y sin seguir redirecciones, y no arranca si no hay clave.
- La salida se valida con el esquema de la seccion 7.3 antes de guardarla. Una salida que no cumple el esquema responde 422.
- Un documento que pide ignorar las instrucciones no cambia `approval_required`: el mock lo trata como texto.
- Las herramientas de escritura exigen `approval_id`. Sin el no se invocan.
- Las skills de fases posteriores estan en el repositorio y declaran que no tienen herramientas activas.
- La lectura de `SKILL.md` rechaza una ruta que sale de `skills/`.
- Un run de otro tenant responde 404.

## Arranque

Sin `ANTHROPIC_API_KEY` el servicio usa el mock. No hace falta clave para los tests.
