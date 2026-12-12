# Local Bridge (diseño, no implementado)

Caneco BT, ZWCAD/AutoCAD y Menfis son aplicaciones de escritorio con licencia en el equipo del ingeniero. El servidor no puede ejecutarlas. El Local Bridge sería un agente instalado en ese equipo que recibe trabajos del backend, ejecuta la herramienta y devuelve el resultado.

Hoy no existe. `GET /api/v1/integrations/connectors` lo devuelve como `needs_configuration` y los tres conectores como `mock`. Mientras sea así, ningún fichero de esas herramientas se presenta como real.

## Modos de un conector

| Modo | Significado |
| --- | --- |
| `mock` | Fichero generado por Ixentia sin la herramienta. Lleva `mock` en el nombre y en el contenido |
| `connected` | Bridge emparejado y versión de la herramienta soportada |
| `needs_configuration` | No hay bridge emparejado o falta configurar la ruta de la herramienta |
| `unsupported_version` | La versión instalada no está en la lista soportada |
| `error` | El último trabajo falló |

## Flujo previsto

1. El usuario empareja el bridge con un código de un solo uso. El bridge obtiene un certificado de cliente propio, ligado a su tenant y a su equipo.
2. El bridge abre una conexión saliente (HTTPS) a Nginx. No abre puertos en el equipo.
3. integration-service publica un trabajo firmado: proyecto, versión del PEM, conector y fichero de entrada con su hash.
4. El bridge valida firma, tenant y hash, guarda una copia de la entrada y ejecuta la herramienta por el mecanismo que soporte oficialmente (línea de comandos, API o importación manual guiada).
5. Devuelve resultado, log y hashes. integration-service valida que el resultado corresponde al proyecto y a la versión del PEM esperados antes de marcarlo `connected`.

## Reglas

- El bridge no recibe tokens de usuario ni secretos de la plataforma. Usa su certificado y trabajos firmados.
- Solo ejecuta los conectores de una lista cerrada, con rutas configuradas por el usuario. Nada de comandos arbitrarios.
- Un resultado sin hash coherente o de otra versión del PEM se rechaza.
- Si no hay automatización fiable, el bridge pide una acción al usuario y espera, en vez de simular el resultado.

## Lo que existe hoy

- Formatos de intercambio propios y documentados: `ixentia-caneco-mock/1` y `ixentia-menfis-mock/1` (XML), DXF ASCII y BC3 FIEBDC-3. Ver [workspace-ia.md](workspace-ia.md).
- `integration-service` con adaptadores mock y el servicio `mock-vendor-service` en la red `vendors`.
