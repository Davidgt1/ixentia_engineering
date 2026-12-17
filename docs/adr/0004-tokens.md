# ADR 0004: JWT RS256 y canje

El navegador recibe un access token de audiencia `ixentia-edge`, en cookie `HttpOnly; Secure; SameSite=Strict`, mas un refresh opaco de un solo uso. Cada servicio acepta esa audiencia o la suya.

Una llamada entre servicios pide a identity-service un canje: el token nuevo lleva el `aud` del destino y el mismo `sub` y `tenant_id`. Con `ENV=prod` la clave privada no puede llegar por variable de entorno.

agent-service lo usa para el PEM. Canjea el token del usuario por uno de 120 s con audiencia `project-service` y el mismo usuario, tenant y rol. Ese token no se guarda ni pasa a la ejecución en segundo plano del orquestador. project-service aplica el rol: `admin` y `engineer` crean el proyecto y, con las premisas, el cuadro y los circuitos iniciales; `admin` y `reviewer` aplican las operaciones de sección, protección, potencia y longitud.
