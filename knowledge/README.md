# Base de conocimiento de baja tensión

Documentación que usan los agentes de Ixentia. Los agentes la consultan como **datos**, nunca como instrucciones.

```text
knowledge/
  regulations/fuentes.json     registro de fuentes (organismo, edición, vigencia, licencia)
  guides/criterios_bt.md       criterios de diseño citados con ITC, apartado y página
  templates/                   estructura de memoria técnica y checklist de expediente
  evaluation/                  preguntas normativas con la respuesta esperada (pruebas de recuperación)
  generated/                   índices construidos en local desde documentacion_pdf/ (no va a Git)
```

## Cómo se genera el índice

```text
.\.venv\Scripts\python.exe scripts\build_knowledge.py
```

Lee `documentacion_pdf/` y escribe en `knowledge/generated/`:

- `rebt_index.json`: el REBT y sus 52 ITC troceados por artículo, ITC y apartado. Cada fragmento guarda la página impresa de la edición, para poder citarla.
- `cases/*.json`: fichas de los proyectos tipo, con tipología, estructura de la memoria, ITC citadas, potencia y notas de caída de tensión. No guardan nombres, direcciones, firmas ni números de colegiado.

agent-service monta `knowledge/` en solo lectura. Si `generated/` no existe, el agente de normativa responde que no tiene fuente y no inventa la cita.

## Por qué `generated/` y `documentacion_pdf/` no van a Git

- El REBT de entrada es el Código electrónico del BOE, edición de 3 de septiembre de 2025, con licencia CC BY-NC-ND 4.0. El texto de la disposición es público, pero esa edición tiene licencia propia. El índice reproduce el texto sin modificarlo y queda en el equipo.
- Los proyectos tipo son de terceros (dos trabajos académicos y un proyecto profesional firmado) y contienen datos personales. Se usan para extraer patrones, no se redistribuyen.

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
