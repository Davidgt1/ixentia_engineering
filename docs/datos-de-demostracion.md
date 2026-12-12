# Datos de demostración

Todos los expedientes, precios y resultados son ficticios. No describen una instalación real.

Las credenciales no se documentan aquí. Salen de `BOOTSTRAP_ADMIN_EMAIL` y `BOOTSTRAP_ADMIN_PASSWORD` en `.env`.

## Semilla de oficina

`scripts/seed_office_demo.py` entra por `https://localhost` con esas variables y carga datos si todavía no están.

Si el código BT-2407 ya existe, no duplica los expedientes. Después, si no hay ninguna validación de agentes, deja un estado de ejemplo usando las mismas rutas que la interfaz (ejecutar agente y verificar):

| Proyecto | Departamentos verificados | Pendiente de verificar | Sin ejecutar |
| --- | --- | --- | --- |
| BT-2407 | Requisitos, Cálculo eléctrico, CAD unifilar, Mediciones | Presupuesto | Documentación, QA técnico, Impacto de revisión, Ingeniero jefe |
| BT-2418 | Ninguno | Requisitos | Los once restantes |

Esa tabla se escribió con la jerarquía de nueve departamentos. Normativa, Diseño eléctrico y Equipos no tienen trabajo de ejemplo, así que en BT-2407 Diseño y Equipos aparecen sin ejecutar aunque sus sucesores estén verificados.

Así la demo enseña los tres casos: trabajo verificado, trabajo esperando a una persona y departamentos bloqueados por la jerarquía. Ningún proyecto sale validado. Las verificaciones las firma el administrador de arranque con el comentario "Revisado en la demo".

| Código | Nombre | Contenido |
| --- | --- | --- |
| BT-2407 | Cuadro general oficinas Norte | Madrid. Cuadros CGBT y CS-P2, circuitos C1 a C6, aparamenta QF1, ID1 y QM1, entregables UNI-01, MEM-01 y PRE-01, requisitos BT-17, BT-19 y BT-24, dos incidencias, un cambio de revisión A hacia B, cinco partidas |
| BT-2418 | Reforma local comercial Chamberí | Circuito de alumbrado y de fuerza, una incidencia baja, partidas y dos avisos |

### PEM de BT-2407

Si el PEM de BT-2407 sigue en la versión 1, la semilla le pone sección y protección con operaciones tipadas (`POST /api/v1/projects/{id}/pem/operations`), lo que lo deja en la versión 11:

| Circuito | Sección | Protección | Para qué |
| --- | --- | --- | --- |
| C1 | 1,5 mm² | 10 A | Caída de tensión por encima del 3 % |
| C2 | 2,5 mm² | 20 A | Protección por debajo de la intensidad de empleo |
| C3 | 4 mm² | 25 A | Incoherencia a propósito: la protección supera la intensidad admisible orientativa del cable (24,3 A) |
| C4 | 6 mm² | 16 A | Correcto |
| C5 | Sin dato | Sin dato | Datos que faltan |
| C6 | 2,5 mm² | 16 A | Correcto |

Al lanzar «Prepara el expediente completo» en el Workspace IA, QA detecta esos problemas y Diseño y Cálculo proponen los cambios. Si el PEM ya tiene cambios, la semilla no lo toca.

### Cifras

La potencia que enseña el panel de BT-2407 suma 31,5 kW. El presupuesto de ese expediente suma 3.222,10 €. El donut del Command Center suma también BT-2418.

Ejemplo de ejecución, con la CA copiada del contenedor de Nginx y sin imprimir secretos:

```text
docker compose cp nginx:/certs/ca.crt %TEMP%\ixentia-ca.crt
```

En PowerShell, `IXENTIA_CA` apunta a ese fichero y se lanza:

```text
.\.venv\Scripts\python.exe scripts\seed_office_demo.py
```

Hace falta el stack en marcha y un administrador ya creado al arrancar identity-service.

## Semilla de la fase 7

`scripts/seed_bt_demo.py` es la semilla descriptiva anterior, usada por el recorrido de `tests/test_e2e_flow.py`. No la sustituye el script de oficina. Si las dos se ejecutan sobre el mismo tenant, los códigos no deben pisarse: el script de oficina se detiene cuando BT-2407 ya existe, pero no borra filas ajenas.

## Qué recalcula el cliente

El porcentaje de trazabilidad es requisitos aprobados frente al total del tenant. El riesgo de la tarjeta sale de las incidencias abiertas, con la ponderación descrita en [frontend.md](frontend.md). Esos dos números no están guardados en una tabla.

## Límites

Volver a lanzar la semilla de oficina no actualiza un expediente ya creado. Para cambiar los datos hay que editar el script y borrar las filas de ese tenant, o usar otro código de proyecto. No se hace desde la documentación un borrado masivo.
