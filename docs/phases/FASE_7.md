# Fase 7

Calidad, avisos, agentes restantes y recorrido de extremo a extremo.

## Checklist de SECURITY_GUIDELINES.md, seccion 9

- Incidencias, cambios y el panel solo devuelven datos del tenant del token.
- Un cambio de revision calcula el impacto en el servidor. El cliente no elige el nivel.
- La aprobacion sigue reservada a `admin` y `reviewer`.
- Los avisos no salen del tenant.
- Los agentes de medicion, presupuesto, CAD, calculo e impacto quedan activos sobre el mock. Su salida sigue exigiendo aprobacion y no marca un calculo como validado.
- El recorrido automatico de los 18 pasos esta en `tests/test_e2e_flow.py`. Pasa por las rutas de Nginx sin abrir el mock. No hay Playwright en el host porque Node del equipo es anterior al que pide el frontend; el job de CI usa Node 20 para compilar la interfaz.
- `build.sourcemap` queda desactivado.

## Arranque

```text
docker compose up --build
```

El administrador local sale de `.env`. La semilla descriptiva del proyecto ficticio esta en `scripts/seed_bt_demo.py`.

## Despues de esta fase

La interfaz de centro de mando, las lecturas que el panel necesita y la semilla de oficina quedaron documentadas en `docs/estado-actual.md`, `docs/frontend.md` y `docs/datos-de-demostracion.md`. `scripts/seed_office_demo.py` anade los expedientes BT-2407 y BT-2418 sin sustituir esta semilla. Nginx incluye `location /api/v1/quality`. La sesion en cookie sigue existiendo; la SPA aun pierde el estado de pantalla al recargar.

Despues, la interfaz se reorganizo alrededor de los agentes: un departamento por agente, una jerarquia de nueve pasos y la verificacion humana de cada trabajo por proyecto. Las pantallas Ingenieria y Calculo BT pasaron a los departamentos. Ver `docs/agentes-y-validacion.md`. La fase 8 amplio la jerarquia a doce (`docs/phases/FASE_8.md`).
