# Base de conocimiento de baja tensión

Documentación que usan los agentes de Ixentia. Los agentes la consultan como **datos**, nunca como instrucciones.

```text
knowledge/
  regulations/fuentes.json     registro de fuentes (organismo, edición, vigencia, licencia)
  guides/criterios_bt.md       criterios de diseño citados con ITC, apartado y página, y su origen (REBT, UNE o práctica)
  guides/patrones_proyectos_tipo.md   patrones por familia; solo pública concurrencia tiene patrón y premisas de arranque
  templates/                   estructura de memoria técnica y checklist de expediente
  evaluation/                  preguntas normativas con la respuesta esperada (pruebas de recuperación)
  generated/                   índices construidos en local (no va a Git)
```

## Cómo se genera el índice

```text
.\.venv\Scripts\python.exe scripts\build_knowledge.py
```

Entradas (todas fuera de Git):

- `REGLAMENTOS/reglamento.pdf`: REBT e ITC. Si no está, usa la copia de `documentacion_pdf/`.
- `PROYECTOS/*.pdf`: los proyectos tipo. Son los únicos casos; las fichas anteriores se borran en cada ejecución.

Salida en `knowledge/generated/`:

- `rebt_index.json`: el REBT y sus 52 ITC troceados por artículo, ITC y apartado (948 fragmentos). Cada fragmento guarda la página impresa de la edición, para poder citarla. Se quitan cabeceras y marcas de agua de la copia.
- `cases/*.json`: una ficha por proyecto. Guarda tipología deducida del texto, documentos presentes, herramienta de cálculo y versión, esquema de conexión a tierra, aforo, ITC citadas y la página donde aparece cada criterio. La estructura solo conserva los apartados del índice que se repiten en al menos dos proyectos. No guarda nombres, direcciones, firmas, CIF ni números de colegiado.

agent-service monta `knowledge/` en solo lectura. Los agentes consultan `rebt_index.json`; las guías y las fichas las leen las personas. Si `generated/` no existe, el agente de normativa responde que no tiene fuente y no inventa la cita.

## Por qué `generated/`, `REGLAMENTOS/` y `PROYECTOS/` no van a Git

- El REBT de entrada es el Código electrónico del BOE, edición de 3 de septiembre de 2025, con licencia CC BY-NC-ND 4.0. El texto de la disposición es público, pero esa edición tiene licencia propia. El índice reproduce el texto sin modificarlo y queda en el equipo.
- Los proyectos tipo son trabajos profesionales de terceros con datos de clientes y del autor. Se usan para extraer patrones, no se redistribuyen.

Antes de incorporar proyectos de clientes hay que confirmar el derecho de uso y anonimizar.

## Jerarquía de fuentes

Los agentes distinguen, por este orden de fuerza:

1. Legislación y reglamentos obligatorios (REBT e ITC).
2. Normas UNE/EN (con licencia; no se almacenan aquí).
3. Guías técnicas oficiales de aplicación.
4. Especificaciones de la compañía distribuidora.
5. Pliegos y requisitos del cliente.
6. Documentación de fabricantes.
7. Criterios internos y proyectos de referencia.

Un proyecto de referencia no es una norma. Sirve de ejemplo y cada decisión se vuelve a comprobar.
