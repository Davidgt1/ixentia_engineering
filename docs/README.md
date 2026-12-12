# Documentación de Ixentia Engineering

Índice de `docs/`. La norma de seguridad sigue siendo `SECURITY_GUIDELINES.md`, en la raíz. Si un documento de producto choca con esa guía, manda la guía.

## Cómo está la aplicación ahora

| Documento | Qué explica |
| --- | --- |
| [estado-actual.md](estado-actual.md) | Qué está construido, qué es simulado y qué queda fuera del MVP |
| [agentes-y-validacion.md](agentes-y-validacion.md) | Núcleo de la aplicación: los doce departamentos-agente, su jerarquía y cómo una persona valida un proyecto |
| [workspace-ia.md](workspace-ia.md) | Orquestador, PEM versionado, propuestas de cambio, ficheros generados (reales y mock), normativa con citas y pantalla Workspace IA |
| [local-bridge.md](local-bridge.md) | Diseño, no implementado, del puente local para ejecutar Caneco, CAD y Menfis |
| [../knowledge/README.md](../knowledge/README.md) | Base de conocimiento de baja tensión: guías, plantillas, índice del REBT y cómo regenerarlo |
| [arquitectura.md](arquitectura.md) | Microservicios, redes, gateway, datos y flujo de una petición |
| [estructura-del-repositorio.md](estructura-del-repositorio.md) | Carpetas, servicios, paquetes compartidos y cómo se organiza el código |
| [frontend.md](frontend.md) | Pantallas, navegación, datos que ve el usuario, estilos y piezas de código |
| [ciberseguridad.md](ciberseguridad.md) | Controles aplicados en esta aplicación (identidad, red, datos, frontend) |
| [datos-de-demostracion.md](datos-de-demostracion.md) | Semillas, expedientes de ejemplo y cómo recargarlos |

El acceso local (URL y credenciales) no se escribe aquí. Vive en `.env` y, si existe, en `ACCESO_LOCAL.txt` en la raíz. Ese archivo está en `.gitignore`.

## Especificación y historia

| Documento | Qué es |
| --- | --- |
| [product/PLAN_MAESTRO.md](product/PLAN_MAESTRO.md) | Especificación de producto y arquitectura. El estado de implementación está en [estado-actual.md](estado-actual.md) |
| [phases/](phases/) | Notas de cada fase: MVP (0 a 7) y capa multiagente (8) |
| [adr/](adr/) | Decisiones que no se reabren sin un ADR nuevo |

## Decisiones de arquitectura

- [adr/0001-gateway.md](adr/0001-gateway.md): Nginx es la única entrada.
- [adr/0002-una-base-por-servicio.md](adr/0002-una-base-por-servicio.md): una base y un rol por servicio.
- [adr/0003-mtls.md](adr/0003-mtls.md): TLS hasta el servicio, con mTLS.
- [adr/0004-tokens.md](adr/0004-tokens.md): JWT RS256, cookie de sesión y canje entre servicios.
