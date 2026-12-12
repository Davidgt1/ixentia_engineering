# ADR 0002: una base por servicio

Cada servicio tiene su base y su rol de Postgres. No hay claves foraneas entre servicios. Lo que cruza la red es un identificador opaco y, cuando hace falta, un evento.

En las tablas de proyecto y documento, PostgreSQL aplica row level security por `tenant_id`. Las consultas tambien filtran por el tenant del token, para que SQLite de los tests y Postgres se comporten igual.

El PEM y su historial (`pem_changes`, con RLS) viven en la base de project-service. Las orquestaciones, tareas, propuestas y ficheros viven en la de agent-service. No hay claves entre las dos: agent-service pide el PEM por HTTP.
