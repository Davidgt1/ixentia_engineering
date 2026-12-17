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

La lista muestra código, nombre, circuitos, potencia, presupuesto, validación de agentes x/12 con su barra, requisitos aprobados, estado y riesgo. **Nuevo proyecto** abre código y nombre. Al crear, `POST /api/v1/projects` guarda un borrador de baja tensión y la aplicación selecciona ese expediente en el Workspace. Un visor no puede crearlo: el servidor responde 403 y la pantalla dice que no se ha podido crear.

La ficha lleva en la cabecera "Validado" o "Validación x/12" y tiene siete pestañas:

| Pestaña | Qué muestra |
| --- | --- |
| Validación | `ValidationChain`: las siete partes del expediente. Pulsar una abre esa parte en este proyecto |
| Unifilar | `UnifilarDiagram`: acometida, cuadros y circuitos. React Flow encaja la vista al cambiar el número de nodos |
| Gemelo 3D | `SwitchgearScene`, cargado con `lazy`. Armarios, aparatos y embarrado. Se puede orbitar |
| Equipos | Tabla de aparamenta del proyecto |
| Presupuesto | `BudgetPage`: partidas, barras por capítulo e importación de un BC3 de ejemplo |
| Calidad | Requisitos, incidencias y cambios de revisión |
| Documentos | Listado y subida. El formulario guarda el formulario en una variable antes del `await` |

Las tablas y listas de estas pestañas están en `components/ProjectSections.tsx` y se reutilizan en los departamentos.

### Workspace IA (`pages/Workspace.tsx`)

Dos zonas que ocupan el alto de la pantalla. El separador solo reparte la anchura, a partir de 1280 px. Arrastrarlo usa el cursor de redimensionar columnas. La anchura del asistente se guarda en `sessionStorage` (`ixentia.assistant-width`), entre 320 px y el ancho libre menos 360 px.

- **Izquierda.** `proyecto.md` en vista previa (`lib/projectDocument.ts` y `components/Markdown.tsx`). No hay pestañas ni una etiqueta «Proyecto». El Markdown se pinta como elementos de React, sin HTML. Encabezado, premisas, cuadros y circuitos, propuestas abiertas y nombres de fichero. Se vuelve a pintar cuando cambian el PEM, las propuestas o los ficheros (consulta cada 3 s).
- **Derecha.** El asistente. El cuadro de texto es una sola caja: el texto arriba, el modelo y el envío dentro del mismo borde. El selector de modelo abre hacia arriba y guarda la elección en `ixentia.model`. Enter envía; Mayús+Enter añade una línea.

Si faltan premisas, el asistente pregunta la siguiente en el chat, con botones cuando la respuesta es cerrada, y no llama a OpenAI. Si el cuadro ya existe, anota la premisa sin crear otro. En un expediente sin circuitos, cuando la lista está completa, el documento pasa a tener cuadro y circuitos, y los atajos del orquestador vuelven a mostrarse: expediente completo, secciones y caídas, presupuesto con Menfis, unifilar. Esas piezas y la revisión de cambios, el visor y la normativa siguen en los departamentos (`components/EngineeringPanels.tsx`). El significado de cada estado está en [workspace-ia.md](workspace-ia.md).

### Partes del expediente (`pages/Department.tsx`)

Siete páginas, una por parte del expediente de pública concurrencia. Cada una muestra solo su trozo de `proyecto.md`, el mismo asistente del Workspace y un botón para aceptar el trabajo de esa parte. La barra señala si no ha empezado, está trabajando, espera aprobación, está en orden o tiene fallos. Un `admin` o un `reviewer` acepta; el servidor vuelve a comprobar el rol y la jerarquía. La supervisión solo se mira: no lanza ni acepta.

| Parte | Qué se ve además del historial |
| --- | --- |
| Memoria | Requisitos y entregables |
| Normativa | Solo las citas que dejó el agente |
| Cálculos | Intensidad estimada, circuitos, aparamenta y estado del conector. Caneco sigue en mock |
| Alumbrado | Si el encargo dijo que la iluminación y las emergencias ya estaban definidas, y los circuitos cuyo nombre lo indica. Sin luminarias inventadas |
| Planos | Unifilar |
| Presupuesto | Mediciones y partidas |
| Revisión | Incidencias, cambios y dictamen x/12 |

Memoria, Cálculos, Planos y Presupuesto enseñan también los ficheros de sus especialistas.

La intensidad estimada es `P / (V · 0,9)` en monofásica y `P / (√3 · V · 0,9)` en trifásica. El texto dice que no sustituye el cálculo de sección. "Lanzar simulación" llama a `POST /api/v1/integrations/caneco/jobs`; la lista solo recuerda los trabajos de esa visita y el aviso "Resultado no validado" no se puede ocultar. Los errores se muestran como un texto genérico.

### Agentes IA (`pages/Agents.tsx`)

Pantalla de supervisión de los siete apartados del expediente. No lanza ni acepta nada, y los nodos no se pulsan.

- Cabecera con proyectos en orden, partes por verificar y partes con fallos, y selector de proyecto.
- Grafo en fila: Memoria, Normativa, Cálculos, Alumbrado, Planos, Presupuesto y Revisión. El color es el estado de esa parte en el proyecto elegido.
- Matriz de proyectos por esas siete partes.
- Historial del proyecto, agrupado por la parte a la que pertenece cada trabajo.

### Perfil (`pages/Profile.tsx`)

Nombre, usuario y contraseña. Guardar el perfil y cambiar la contraseña envían la contraseña actual. Crear un workspace usa `POST /api/v1/auth/workspaces`. Renombrar usa `POST /api/v1/auth/workspaces/{id}/name`. Abrir uno cambia la sesión. Knowledge Studio ya no tiene entrada en la aplicación.

### Piezas de validación

- `lib/departments.ts`: los doce especialistas y las siete partes (`PARTS`) que los agrupan. `partStatus` resume el estado de la parte. `STATUS_VIEW`, `statusMap`, `blockers` y `verifiedCount` siguen igual.
- `components/ValidationChain.tsx`: `StatusDot` y las siete partes. La ficha y la revisión las usan.
- `lib/queries.ts`: `useValidations` (clave `validations`) y `useMe` (clave `me`). Para el Workspace: `useOrchestrations` y `useOrchestration` (se refrescan mientras corre), `useTasks` (cada 5 s), `useProposals`, `useArtifacts`, `useArtifact`, `usePem`, `useConnectors`, `useCitations` y `useCodexModels`.

| Estado | Texto | Color |
| --- | --- | --- |
| Sin fila | Sin ejecutar | Gris |
| `pending` | Por verificar | Ámbar |
| `approved` | Verificado | Verde |
| `rejected` | Rechazado | Rojo |
| `outdated` | Repetir | Azul |

## Layout

`components/Layout.tsx` pinta la barra lateral. El botón de plegar está en la cabecera de la propia barra, junto a la marca, no en la barra superior. Abierta mide 256 px. Plegada mide 56 px y deja el icono de cada entrada, con el nombre en `title` y `aria-label`. El aviso de cálculos simulados se oculta al plegar.

- General: Command Center, Proyectos y Workspace IA.
- Expediente: las siete partes, con un `StatusDot` del proyecto activo. Encima, el selector de workspace: cambiarlo llama a `POST /api/v1/auth/workspaces/{id}/open` y deja la sesión en ese tenant.
- Supervisión: Agentes IA, los siete apartados.
- Cuenta: Perfil.

La cabecera enseña el usuario de `GET /api/v1/auth/me` y abre el perfil. Salir llama a `POST /api/v1/auth/logout` y limpia el estado local.

`App.tsx` guarda la sección, el proyecto abierto en la ficha y el proyecto elegido. Si no se ha elegido ninguno, el activo es el primero de la lista. Al cargar, `authed` empieza sin decidir: se llama a `GET /api/v1/auth/me` y, si responde, se entra sin volver a pedir la contraseña. Crear un proyecto desde Proyectos deja elegido ese id y abre el Workspace.

## Datos en el cliente

`lib/api.ts` envía `credentials: "include"` y, en POST, PUT, PATCH y DELETE, la cabecera `X-CSRF-Token` leída de la cookie `csrf_token` (esa cookie no es HttpOnly; la de sesión sí). No guarda el JWT en `localStorage`. Un 401 que no sea el login ni el refresco llama una vez a `POST /api/v1/auth/refresh` y reintenta.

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

No elige el nivel de impacto de un cambio de revisión: lo calcula quality-service. No aplica secciones ni protecciones por su cuenta: acepta propuestas y el servidor comprueba rol y versión. El alta del cuadro y de los circuitos iniciales sale de las premisas que ha escrito el usuario, no del modelo. No marca un cálculo mock como validado. No interpreta como HTML el `proyecto.md` ni los ficheros generados. No llama a `/mock/` ni a los servicios por su nombre de Docker. No pone secretos en variables `VITE_*`.
