# Ingesta de documentos (Knowledge Studio, fase 4)

Biblioteca de conocimiento por organización, en document-service. No es un servicio nuevo: reutiliza la validación de ficheros, MinIO y el aislamiento por tenant. Los documentos de un proyecto siguen en sus tablas; la biblioteca es aparte.

## Qué se acepta

PDF, Markdown, TXT y JSON. Hasta 25 MB, 1 500 páginas y 20 000 fragmentos. El nombre no puede llevar rutas ni `..`. Se comprueba la firma `%PDF-` en los PDF, se rechaza el patrón EICAR, los bytes nulos y el texto que no sea UTF-8. El JSON tiene que parsear y no pasar de 20 niveles.

No hay OCR. Un PDF de solo imágenes se guarda como **parcial** y se avisa de las páginas sin texto.

## Metadatos

Quien sube indica título, tipo de conocimiento, origen, edición, descripción y hasta 10 etiquetas. El esquema es `LibraryMetadata` v1, con `extra="forbid"`. Los ocho tipos son requisito normativo, procedimiento, cálculo, tabla, especificación de fabricante, ejemplo de proyecto, criterio interno y recomendación técnica.

## Procesado

La subida responde 202 con estado `pending`. El procesado corre en el proceso de document-service, con dos tareas a la vez y 180 s de tope. Extrae con PyMuPDF: texto por bloques, tablas con `find_tables` a Markdown, y títulos (numerados, líneas ITC-BT o mayúsculas) como apartado. Markdown, TXT y JSON se trocean sin PyMuPDF. Cada fragmento guarda apartado, páginas y tipo (`text` o `table`), de unos 1 200 caracteres.

El SHA-256 evita duplicados activos (409). Si se indica `replaces_id`, el anterior se archiva y la versión sube en uno.

Estados: `pending`, `processing`, `processed`, `partial`, `failed`, `archived`. Un documento atascado en pendiente o procesando se vuelve a encolar al listar la biblioteca.

## Búsqueda

En PostgreSQL, `library_chunks.tsv` es un `tsvector` generado en español, con índice GIN. La consulta usa `websearch_to_tsquery` y `ts_rank_cd`. En las pruebas (SQLite) el mismo código puntúa por términos.

## API

Prefijo `/api/v1/documents/library`. El JWT es de document-service. Lectura para cualquier rol; escritura solo `admin`, con CSRF si la sesión va por cookie.

| Método y ruta | Qué hace |
| --- | --- |
| `GET /` | Lista, con filtro por tipo y estado |
| `GET /stats` | Conteos |
| `GET /search?q=` | Fragmentos con cita. `q` de 2 a 300 caracteres, hasta 20 resultados |
| `GET /{id}`, `GET /{id}/chunks` | Ficha y fragmentos |
| `POST /` | Subida multipart. 202 |
| `POST /{id}/reprocess`, `/archive`, `/unarchive` | Admin |
| `DELETE /{id}` | Admin. Borra fragmentos y el objeto |

La cita de un fragmento es `Fuente: {título} — {apartado o Sin apartado} — Página N`.

## Datos

Tablas `library_documents` y `library_chunks`, creadas al arrancar. En PostgreSQL tienen RLS forzado: la política exige `tenant_id = current_setting('app.tenant_id')`. El ajuste es local a la transacción y se vuelve a fijar después de cada commit.

## Límites

- El texto extraído es un dato. No se ejecuta ni se trata como instrucción.
- No hay embeddings. La columna vectorial antigua de los documentos de proyecto no se usa aquí.
- El procesado vive en el proceso del servicio. Si se reinicia a mitad, el listado reencola lo pendiente.
