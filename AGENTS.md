# Ixentia Engineering

Lee `SECURITY_GUIDELINES.md` y `docs/product/PLAN_MAESTRO.md` antes de cambiar código. Si chocan, manda la guía de seguridad.

- La aplicación es un sistema de microservicios. Nginx es el único punto publicado.
- Cada servicio tiene su base de datos y valida el JWT (RS256, `aud`, `iss`, `exp`, `sub`, `tenant_id`) aunque la llamada llegue de la red interna.
- Denegar por defecto. No debilitar autenticación, autorización, CSP, rate limit, timeouts ni TLS para hacer pasar una prueba.
- No escribir secretos en código, imágenes ni variables `VITE_*`. Los placeholders son `CHANGE_ME`.
- Validar entradas con Pydantic (`extra="forbid"` y límites) y no devolver el modelo ORM.
- No usar `eval`, `exec`, `pickle`, `yaml.load`, `shell=True` ni `dangerouslySetInnerHTML` sin `DOMPurify`.
- Al cerrar un cambio, recorrer la checklist de la sección 9 de `SECURITY_GUIDELINES.md` y decir qué puntos aplican.
