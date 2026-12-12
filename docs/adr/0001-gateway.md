# ADR 0001: Nginx es la unica entrada

El navegador solo habla con Nginx por HTTPS. Los servicios no publican puertos en el host. El mock de fabricantes no tiene ruta en el gateway.

Nginx termina TLS con el cliente y abre mTLS hacia cada servicio. La identidad no se inventa en cabeceras: se reenvia la cookie o el bearer que ya firmo identity-service.

Las rutas nuevas del PEM, del orquestador y de los conectores pasan por las `location` que ya existían (`/api/v1/projects`, `/api/v1/agents`, `/api/v1/integrations`). No se publicó ningún puerto más.
