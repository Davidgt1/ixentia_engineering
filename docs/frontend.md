# Frontend

La interfaz es una SPA en `apps/web`: React, Vite, TypeScript y Tailwind. Los gráficos usan Recharts, el unifilar y el flujo de agentes usan React Flow (`@xyflow/react`), la vista de cuadros usa Three.js y los iconos son de `lucide-react`. La fuente es Inter Variable, empaquetada con `@fontsource-variable/inter`. No hay peticiones a un CDN.

shadcn/ui no está instalado como paquete. `components/ui` sigue el mismo patrón (variantes, `className` con `cn`) con los colores de Ixentia.

## Cómo se ve

Tema oscuro de centro de mando, definido en `apps/web/tailwind.config.js` y `apps/web/src/index.css`.

| Token | Hex | Uso |
| --- | --- | --- |
| `night` | `#07111F` | Fondo |
| `deep` | `#0A1828` | Fondos hundidos, nodos de circuito |
| `panel` | `#102238` | Paneles |
| `raised` | `#15304D` | Superficie elevada |
| `edge` | `#1C3756` | Bordes |
| `mist` | `#8EA6C1` | Texto secundario |
| `electric` | `#00A8FF` | Acción principal, cuadros, enlaces |
| `ai` | `#32D5F5` | Agentes, circuitos monofásicos |
| `ok` | `#20D6A0` | Correcto, sistema en línea, trifásico |
| `risk` | `#FFB547` | Aviso, acometida, riesgo medio |
| `fault` | `#FF5C70` | Error, riesgo alto, incidencia alta |

La tipografía de interfaz es Inter. Los códigos de circuito, importes y magnitudes usan monoespaciada del sistema. El fondo general de la aplicación autenticada lleva la clase `grid-backdrop`. La landing de acceso añade un canvas animado.

Sombras: `shadow-glow` (halo azul) y `shadow-panel`. La animación `pulse-dot` marca "Sistema en línea" y la pastilla de la landing.

## Pantallas

### Acceso (`pages/Login.tsx`)

Dos columnas en pantalla ancha. A la izquierda, la marca, el titular y tres tarjetas (unifilar, agentes, riesgo). A la derecha, el formulario. El error de credenciales es el texto genérico "Credenciales no válidas".

`components/ElectricBackdrop.tsx` dibuja en un canvas, detrás del contenido:

- pistas de circuito en tramos ortogonales y a 45°, con contactos en los extremos;
- pulsos que recorren esas pistas;
- un arco breve entre contactos cercanos;
- tres senoides (L1, L2, L3) a la altura de la leyenda "400 V · 50 Hz".

El canvas es decorativo (`aria-hidden`, `pointer-events-none`). Si el sistema pide reducir movimiento, se pinta un solo fotograma. No inyecta HTML ni estilos.

### Command Center (`pages/Dashboard.tsx`)

Cuatro indicadores: proyectos activos, proyectos validados por toda la jerarquía (x/n), trabajos de agentes por verificar y porcentaje de requisitos aprobados.

Debajo: tareas de agentes de las últimas orquestaciones (se refresca cada 5 s), cambios propuestos pendientes de decisión, barras apiladas de potencia (alumbrado, fuerza 230 V, trifásica 400 V), últimas ejecuciones de agentes con el código del proyecto y su estado de verificación, riesgo por proyecto, donut de presupuesto, incidencias abiertas y alertas (avisos más requisitos). Pulsar un proyecto abre su ficha.

El riesgo no viene del servidor. `lib/format.ts` lo calcula en el cliente: incidencia alta 45, media 25, baja 10, con tope 100. A partir de 60 es "Riesgo alto"; a partir de 25, "Riesgo medio"; si no, "Riesgo bajo".

### Proyectos (`pages/Projects.tsx` y `pages/ProjectDetail.tsx`)

La lista muestra código, nombre, circuitos, potencia, presupuesto, validación de agentes x/12 con su barra, requisitos aprobados, estado y riesgo.

La ficha lleva en la cabecera "Validado" o "Validación x/12" y tiene siete pestañas:

| Pestaña | Qué muestra |
| --- | --- |
| Validación | `ValidationChain`: los doce departamentos por fase, con su estado. Pulsar uno abre ese departamento en este proyecto |
| Unifilar | `UnifilarDiagram`: acometida, cuadros y circuitos. React Flow encaja la vista al cambiar el número de nodos |
| Gemelo 3D | `SwitchgearScene`, cargado con `lazy`. Armarios, aparatos y embarrado. Se puede orbitar |
| Equipos | Tabla de aparamenta del proyecto |
| Presupuesto | `BudgetPage`: partidas, barras por capítulo e importación de un BC3 de ejemplo |
| Calidad | Requisitos, incidencias y cambios de revisión |
| Documentos | Listado y subida. El formulario guarda el formulario en una variable antes del `await` |

Las tablas y listas de estas pestañas están en `components/ProjectSections.tsx` y se reutilizan en los departamentos.

### Workspace IA (`pages/Workspace.tsx`)

Pantalla de trabajo con el orquestador. Usa el proyecto activo. Tres zonas:

- **Explorador** (izquierda): proyecto y versión del PEM, árbol de cuadros y circuitos con potencia, sección y protección, y la lista de ficheros generados con su modo (mock, interno). Pulsar un fichero lo abre en la pestaña Artefacto.
- **Área de trabajo** (centro), con pestañas:
  - Tareas: `TaskBoard`, una tarjeta por agente de la orquestación elegida con su estado (`TASK_VIEW`). Al pulsar una se abre la ventana del agente: resumen, hallazgos por severidad, bloqueos, preguntas, avisos, supuestos, citas e impacto aguas abajo.
  - Cambios: `ProposalReview`. Cada propuesta enseña el antes tachado y el después, motivo, riesgo y entregables afectados. Aceptar y Rechazar solo para `admin` y `reviewer`. Debajo, el historial de decisiones.
  - Artefacto: `ArtifactViewer`. El contenido va en un `<pre>`, con un aviso fijo si el fichero es mock y enlace de descarga.
  - Normativa: `NormativaSearch`, búsqueda con filtro de ITC y `CitationList`.
- **Panel del orquestador** (derecha): orquestaciones del proyecto como conversación, atajos (expediente completo, revisar secciones y caídas, presupuesto con exportación a Menfis, unifilar), instrucción libre y botón de cancelar mientras corre.

Las piezas están en `components/EngineeringPanels.tsx` y se reutilizan en los departamentos. El significado de cada estado está en [workspace-ia.md](workspace-ia.md).

### Departamentos (`pages/Department.tsx`)

Una página por agente, con la misma estructura. Las reglas de validación están en [agentes-y-validacion.md](agentes-y-validacion.md).

- Cabecera: icono, nombre, misión y selector de proyecto (`ProjectSelect`). Cambiar el proyecto aquí cambia el proyecto activo de toda la barra lateral.
- "Qué comprueba el agente": tres comprobaciones fijas de `lib/departments.ts`.
- El trabajo del departamento, a la izquierda.
- `AgentPanel`, a la derecha.

| Departamento | Trabajo que enseña |
| --- | --- |
| Requisitos | Cobertura de requisitos aprobados y lista |
| Normativa | Buscador de normativa con citas |
| Diseño eléctrico | Tabla de circuitos del PEM y revisión de cambios propuestos |
| Cálculo eléctrico | Unifilar seleccionable, intensidad estimada del circuito, barras de carga, simulación Caneco, tabla de circuitos del PEM y revisión de cambios |
| Equipos | Aparamenta del proyecto |
| CAD unifilar | Unifilar o gemelo 3D, y cifras de coherencia (cuadros, circuitos, circuitos sin cuadro) |
| Mediciones | Longitud de línea por circuito, tabla de circuitos y aparamenta |
| Presupuesto | `BudgetPage`: partidas, barras por capítulo e importación BC3 de ejemplo |
| Documentación | Entregables y documentos del proyecto, con subida |
| QA técnico | Incidencias abiertas y requisitos |
| Impacto de revisión | Cambios de revisión con su impacto calculado por quality-service |
| Ingeniero jefe | Dictamen (válido o en validación), avance x/12 y la cadena completa |

Cálculo eléctrico, CAD unifilar, Mediciones, Presupuesto y Documentación enseñan además, debajo del trabajo, los ficheros que ha generado su agente (`AgentFiles`), con visor.

La intensidad estimada de Cálculo eléctrico es `P / (V · 0,9)` en monofásica y `P / (√3 · V · 0,9)` en trifásica. El texto dice que no sustituye el cálculo de sección. "Lanzar simulación" llama a `POST /api/v1/integrations/caneco/jobs`; la lista solo recuerda los trabajos de esa visita y el aviso "Resultado no validado" no se puede ocultar.

### Panel del agente (`components/AgentPanel.tsx`)

- Fase, nombre del agente y estado en el proyecto.
- "Depende de": cada requisito previo con su estado.
- Instrucción editable y botón "Ejecutar agente" (o "Repetir el trabajo" si ya hay uno). Hace `POST /api/v1/agents/orchestrations` con `agents: [agent_id]`, consulta la orquestación hasta que termina e invalida `runs`, `validations`, `proposals` y `artifacts`.
- Último trabajo: resumen, bloqueos, preguntas abiertas, riesgos, acciones, número de citas y ficheros, versión del PEM, confianza y proveedor (determinista, mock o Claude). Si ya hay decisión, su comentario.
- "Tu verificación": con el trabajo en `pending`, comentario opcional y botones Verificar y Rechazar. Los dos botones se desactivan si el rol no es `admin` ni `reviewer`; Verificar, además, si falta algún requisito previo. El panel dice por qué. El servidor repite las dos comprobaciones.

Los errores se muestran como un texto genérico; no se pinta la respuesta del servidor.

### Agentes IA (`pages/Agents.tsx`)

Pantalla de supervisión. No ejecuta agentes: lleva al departamento.

- Cabecera con proyectos validados, trabajos por verificar y rechazados, y selector de proyecto.
- "Jerarquía de validación": React Flow con un nodo por departamento, en columnas por fase. El color del nodo es el estado en el proyecto elegido. Las aristas salen de `requires`, toman el color del departamento de origen y se animan cuando está verificado.
- "Estado por proyecto y agente": matriz de todos los proyectos por los doce departamentos. Cada celda abre ese departamento en ese proyecto.
- "Historial del proyecto": ejecuciones del proyecto, con su estado o "Sustituido" si hay un trabajo más reciente del mismo agente, y el comentario de la revisión.

### Piezas de validación

- `lib/departments.ts`: los doce departamentos (id, nombre, fase, icono, requisitos, misión, comprobaciones, instrucción), `STATUS_VIEW` con texto y color de cada estado, `statusMap`, `blockers` y `verifiedCount`.
- `components/ValidationChain.tsx`: `StatusDot` y la cadena por fases que usan la ficha y el Ingeniero jefe.
- `lib/queries.ts`: `useValidations` (clave `validations`) y `useMe` (clave `me`). Para el Workspace: `useOrchestrations` y `useOrchestration` (se refrescan mientras corre), `useTasks` (cada 5 s), `useProposals`, `useArtifacts`, `useArtifact`, `usePem`, `useConnectors` y `useCitations`.

| Estado | Texto | Color |
| --- | --- | --- |
| Sin fila | Sin ejecutar | Gris |
| `pending` | Por verificar | Ámbar |
| `approved` | Verificado | Verde |
| `rejected` | Rechazado | Rojo |
| `outdated` | Repetir | Azul |

## Layout

`components/Layout.tsx` pinta la barra lateral en tres grupos:

- General: Command Center, Proyectos y Workspace IA.
- Departamentos: los doce, con el número de fase y un `StatusDot` del proyecto activo, cuyo código aparece junto al título del grupo.
- Supervisión: Agentes IA.

Debajo, el aviso de que los agentes y los resultados de fabricante son simulados y de que la validación la decide una persona. La cabecera enseña el usuario de `GET /api/v1/auth/me`. Salir llama al logout y limpia el estado local.

`App.tsx` guarda la sección, el proyecto abierto en la ficha y el proyecto elegido. Si no se ha elegido ninguno, el activo es el primero de la lista.

## Datos en el cliente

`lib/api.ts` envía `credentials: "include"` y, en POST, PUT, PATCH y DELETE, la cabecera `X-CSRF-Token` leída de la cookie `csrf_token` (esa cookie no es HttpOnly; la de sesión sí). No guarda el JWT en `localStorage`.

`lib/queries.ts` agrupa las lecturas. `usePortfolio` pide circuitos y presupuesto de cada proyecto para las tarjetas y el panel. React Query reintenta una vez y no refetch al volver a la pestaña.

Los importes usan `es-ES` (`3222,10 €`, `31,5 kW`).

## Estilos de componentes

- `button`: variante por defecto azul eléctrico, más `outline` y `ghost`.
- `card` y `CardHeader`: panel con borde `edge` y sombra de panel.
- `badge`: tonos `blue`, `cyan`, `green`, `amber`, `red`, `slate`, con opción de pulso.
- `progress`: ancho por propiedad `style`, no por una clase generada.
- `StatusMark`: traduce el estado de dominio a una etiqueta.

React Flow lleva su CSS (`@xyflow/react/dist/style.css`). `index.css` oscurece la atribución y los controles para que no rompan el tema. El lienzo del diagrama usa fondo transparente para dejar ver la cuadrícula de la página.

## Build y CSP

El build es `tsc --noEmit && vite build` dentro de la imagen. `build.sourcemap` está desactivado. La CSP de Nginx es `default-src 'self'` para scripts, sin estilos inline de terceros. Los `style` de React se aplican por CSSOM y no piden `'unsafe-inline'` en `script-src`.

Recharts 2.15 avisa de que esa rama ya no recibe mantenimiento. Está fijada en el lockfile. Subir a la rama 3 es un cambio pendiente, no un parche silencioso.

## Qué no hace la interfaz

No elige el nivel de impacto de un cambio de revisión: lo calcula quality-service. No aplica cambios al PEM: acepta propuestas y el servidor comprueba rol y versión. No marca un cálculo mock como validado. No interpreta como HTML el contenido de los ficheros generados. No llama a `/mock/` ni a los servicios por su nombre de Docker. No pone secretos en variables `VITE_*`.
