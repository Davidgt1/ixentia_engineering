# ADR 0001: Nginx es la unica entrada

El navegador solo habla con Nginx por HTTPS. Los servicios no publican puertos en el host. El mock de fabricantes no tiene ruta en el gateway.

Nginx termina TLS con el cliente y abre mTLS hacia cada servicio. La identidad no se inventa en cabeceras: se reenvia la cookie o el bearer que ya firmo identity-service.
