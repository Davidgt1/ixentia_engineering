# Búsqueda con citas (Knowledge Studio, fase 5)

Hay dos índices y se consultan por separado. No hay embeddings ni reranking semántico.

| Índice | Dónde | Cómo busca |
| --- | --- | --- |
| REBT e ITC | `knowledge/generated/rebt_index.json`, en memoria de agent-service | BM25 |
| Biblioteca del tenant | document-service | FTS de PostgreSQL en español |

## Cómo se combinan

`application/retrieval.py` convierte cada acierto en un `Evidence` con la cita ya escrita y fusiona las dos listas por rango recíproco (k = 60). El identificador de cada fragmento de esa ejecución es `E1`, `E2`, …

Citas:

- REBT: `Fuente: REBT — {ITC} — Apartado {primer número del apartado, o el apartado entero} — Página {n}`.
- Biblioteca: la que devuelve document-service, `Fuente: {título} — {apartado} — Página {n}`.

Si no hay fragmento, la respuesta lo dice. No se inventa artículo, apartado ni página.

## Quién busca dónde

Un agente solo consulta las fuentes de su configuración. El REBT se referencia como `rebt-boe-codigo-326`. Un documento de la biblioteca, como `doc.` más su UUID. `GET /api/v1/agents/studio/knowledge` lista ambas. Un documento archivado no sale y no se puede asignar.

agent-service no lee la base de document-service. Canjea el token del usuario por uno de 120 s con audiencia `document-service` y llama por mTLS. Si la biblioteca no responde, la búsqueda del REBT sigue y se añade un aviso. Guardar un agente que cita un `doc.` cuando document-service no responde devuelve 503, para no dar por válida una fuente que no se ha podido comprobar. Una configuración que solo usa el REBT no necesita esa llamada.

`GET /api/v1/agents/studio/knowledge/search?q=` busca en el REBT y en toda la biblioteca que el usuario puede leer. Con `source` repetido, solo en esas fuentes.

## Qué no hace

- No hay búsqueda vectorial. pgvector sigue en los documentos de proyecto, con un embedding que es un hash, y no entra en esta búsqueda.
- La fusión es léxica. Dos textos que dicen lo mismo con otras palabras no se acercan.
- Las fichas de proyectos de `knowledge/generated/cases/` no están en ninguno de los dos índices.
