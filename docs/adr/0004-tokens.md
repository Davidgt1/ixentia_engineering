# ADR 0004: JWT RS256 y canje

El navegador recibe un access token de audiencia `ixentia-edge`, en cookie `HttpOnly; Secure; SameSite=Strict`, mas un refresh opaco de un solo uso. Cada servicio acepta esa audiencia o la suya.

Una llamada entre servicios pide a identity-service un canje: el token nuevo lleva el `aud` del destino y el mismo `sub` y `tenant_id`. Con `ENV=prod` la clave privada no puede llegar por variable de entorno.
