# Fase 2

Documentos, extraccion y busqueda por tenant.

## Estado en diciembre de 2026

La subida de documentos del expediente sigue en document-service. La búsqueda normativa de los agentes es otra cosa: un índice BM25 local del REBT, montado en solo lectura, que no ingiere todavía los PDF que sube el usuario. Ver `docs/workspace-ia.md` y `knowledge/README.md`.

## Checklist de SECURITY_GUIDELINES.md, seccion 9

- La subida exige JWT. Un rol `viewer` recibe 403. Otro tenant recibe 404 aunque conozca el identificador.
- El fichero se valida por tamano, extension y bytes magicos. EICAR se rechaza con 422 y el mismo mensaje generico. El nombre guardado es un UUID, no el nombre original.
- El objeto queda bajo el prefijo del tenant. Si `MINIO_ENDPOINT` esta vacio, los tests usan una tabla local; en Compose el destino es MinIO con TLS.
- La extraccion usa `pypdf`, `python-docx` y `openpyxl`. No hay `eval` ni ejecucion del contenido. Un texto que parezca una instruccion se guarda como dato.
- El embedding es un vector de hash de 32 dimensiones, no un modelo semantico. En PostgreSQL se crea la extension `vector` y la columna `embedding_vec`. La busqueda filtra siempre por `tenant_id`.
- La deduplicacion reutiliza el objeto cuando el SHA-256 ya existe en el mismo proyecto y tenant, y crea una revision nueva.
- Los eventos `document.document.processed` y `document.document.failed` salen por el outbox.

## Arranque

```text
docker compose up --build document-service nginx
```
