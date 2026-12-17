# Cómo funciona Ixentia Engineering ahora

Fecha: 12 de diciembre de 2026. Este documento describe el comportamiento que está en `main` (`9b8b476`), no el plan de lo que vendrá después.

La aplicación es un centro de control de proyectos eléctricos de baja tensión. El navegador solo habla con Nginx. Detrás hay un servicio por tema (identidad, proyecto, documentos, presupuesto, calidad, agentes, conectores), cada uno con su base de datos. Los agentes leen el expediente, calculan y proponen. Una persona acepta los cambios y verifica cada departamento. Nada de eso firma un proyecto ante un organismo.

Las credenciales de este equipo no van aquí. Están en `.env`.

## Qué puedes hacer hoy

1. Entrar en `https://localhost` y ver la cartera (Command Center y Proyectos).
2. Abrir un expediente: unifilar, vista 3D, equipos, presupuesto, calidad y documentos.
3. Pedirle al orquestador, en Workspace IA, que prepare el expediente, revise secciones, dibuje el unifilar o genere el presupuesto.
4. Ver la tarea de cada uno de los doce agentes, con hallazgos, citas y ficheros.
5. Aceptar o rechazar un cambio propuesto (sección, protección, potencia o longitud de un circuito que ya existe).
6. Verificar o rechazar el trabajo de cada departamento, en el orden de la jerarquía.
7. Buscar en el REBT y ver la cita (ITC, apartado, página) si el índice local está generado.

Con la semilla de oficina hay dos expedientes inventados, BT-2407 y BT-2418. BT-2407 trae secciones y protecciones con errores a propósito para que el agente de QA los encuentre.

## Recorrido de una petición

```text
Navegador
  → Nginx (puertos 80 y 443, el único publicado)
    → el servicio que corresponde a la ruta
      → su propia base de datos
```

Nginx termina el TLS con el navegador y llama a cada servicio con TLS mutuo. La red interna no se fía: cada servicio vuelve a comprobar el token, la audiencia, el usuario y el tenant. Un servicio no lee la base de otro. Si agent-service necesita el expediente, se lo pide a project-service por HTTP.

La sesión va en una cookie que el JavaScript de la página no puede leer. Las peticiones que cambian datos llevan además una cabecera contra falsificación. La identidad (quién eres, de qué oficina, qué rol tienes) sale del token, nunca de un campo del formulario.

La interfaz no cambia la dirección al pasar de pantalla. La sección abierta vive en el navegador: si recargas, hay que volver a entrar.

## Roles

| Rol | Qué puede hacer |
| --- | --- |
| Administrador y revisor | Lanzar agentes, aceptar o rechazar cambios del expediente y verificar o rechazar departamentos |
| Ingeniero | Lanzar agentes. No decide cambios ni verificaciones |
| Consulta | Solo mira |

El servidor repite esas comprobaciones. Ocultar un botón en la pantalla no es el control.

## El expediente

project-service guarda el modelo del proyecto (PEM): cuadros, circuitos, equipos y entregables, más una versión (`pem_version`) y un historial de cambios.

Cada cambio es una operación concreta sobre un circuito que ya existe: sección, protección, potencia o longitud. La petición lleva la versión que el usuario estaba viendo. Si alguien cambió el expediente mientras tanto, el servidor responde conflicto y no aplica nada. Sección y protección solo aceptan valores normalizados.

Ese historial guarda quién lo hizo, qué había antes, qué quedó después y, si vino de un agente, qué propuesta era.

## Los doce agentes

No llaman a un modelo de lenguaje. Son cálculos fijos sobre una copia del expediente. La intensidad admisible del cable es orientativa (cobre, PVC, un método de instalación) y no hay cortocircuito ni selectividad. El detalle de las fórmulas está en `knowledge/guides/criterios_bt.md`.

| Agente | Qué hace con el expediente |
| --- | --- |
| Requisitos | Potencia instalada, datos que faltan y si la instalación necesita proyecto |
| Normativa | ITC que aplican, con cita, separando obligación y recomendación |
| Diseño eléctrico | Propone la protección de cada circuito (la intensidad de empleo no puede superar el calibre) |
| Cálculo | Propone la sección por caída de tensión y por lo que aguanta el cable. Escribe la entrada de Caneco |
| CAD | Dibuja el unifilar |
| Equipos | Deriva automáticos y diferenciales del cálculo y avisa de los que faltan |
| Mediciones | Cantidades de cable, protecciones y cuadros |
| Presupuesto | Partidas y precios, y la exportación a Menfis |
| Documentación | Borrador de memoria técnica |
| QA | Busca contradicciones: protección mayor que el cable, protección corta, caída fuera de límite, datos vacíos, resultados de otra versión |
| Impacto | Qué departamentos y entregables quedan desfasados |
| Ingeniero jefe | Dictamen preliminar con bloqueos y lo que falta por verificar |

El orden lo impone el servidor. Diseño no se verifica si Requisitos y Normativa no están verificados. Cálculo espera a Diseño. Y así hasta el ingeniero jefe, que espera a QA y a Impacto.

## Qué pasa al pedir trabajo al orquestador

En Workspace IA escribes una instrucción o pulsas un atajo («Prepara el expediente completo», revisar secciones, presupuesto, unifilar).

1. El orquestador clasifica la frase por palabras clave y elige los agentes. No extrae circuitos nuevos de un texto libre.
2. Lee el expediente con el token de quien ha entrado, canjeado por uno de corta duración y audiencia de project-service. Ese token no se guarda ni pasa al trabajo en segundo plano.
3. Crea una tarea por agente y responde enseguida. Las tareas del mismo nivel corren a la vez. Si una falla, las que dependen de ella quedan bloqueadas.
4. Cada agente devuelve un resultado con el mismo contrato: resumen, hallazgos, cambios propuestos, citas, ficheros, preguntas y la versión del expediente que usó.
5. Puedes cancelar mientras corre.

Límites: 20 tareas por petición, 3 peticiones activas a la vez por oficina, 30 segundos por tarea y 2 intentos.

Los cambios propuestos se quedan en espera. El agente no escribe en el expediente.

## Qué pasa al aceptar un cambio

Solo un administrador o un revisor. El servidor vuelve a leer el expediente:

- Si el valor actual ya no es el «antes» de la propuesta, la marca como sustituida y no la aplica.
- Si coincide, aplica la operación, sube la versión y anota quién propuso y quién aceptó.
- Los departamentos posteriores a ese agente pasan a «Repetir», estuvieran verificados o no, porque se apoyaban en un dato que ha cambiado.
- Otras propuestas abiertas del mismo circuito y del mismo campo quedan sustituidas.

Rechazar solo guarda la decisión y el comentario. No hay todavía un botón de «pedir modificaciones»: se rechaza y se vuelve a lanzar el agente.

## La validación humana

Independiente de aceptar un cambio. En cada departamento, «Ejecutar agente» lanza a ese especialista. El trabajo queda «Por verificar». Verificar o rechazar lo hacen el administrador y el revisor, y solo si los departamentos de los que depende ya están verificados.

El proyecto sale como validado cuando los doce están verificados. Es una decisión interna de la aplicación.

## Normativa

El agente de normativa y la pestaña Normativa buscan en un índice local del REBT (búsqueda por palabras, no vectorial). Cada resultado dice documento, edición, ITC, apartado, páginas y si el fragmento es obligación, recomendación o informativo. Ese texto se cita. No se ejecuta como una instrucción.

El índice no viaja con el código: se genera en el equipo con `scripts/build_knowledge.py` a partir de los PDF de `documentacion_pdf/`. Sin ese índice, la búsqueda vuelve vacía y el agente lo dice.

## Ficheros que salen de los agentes

| Fichero | Qué es de verdad |
| --- | --- |
| `caneco_entrada.mock.xml` y `caneco_resultado.mock.xml` | XML propio de Ixentia. Caneco no los ha abierto |
| `unifilar.dxf` | Dibujo DXF generado desde el expediente |
| `unifilar.mock.dwg` | Un marcador con JSON. No es un DWG de AutoCAD |
| `mediciones.csv` | Cantidades calculadas por Ixentia |
| `presupuesto.mock.bc3` y `menfis_importacion.mock.xml` | Formato de intercambio con precios inventados. Menfis no los ha importado |
| `memoria_tecnica.md` | Borrador de memoria |

El visor los enseña como texto y avisa cuando son mock. La descarga va como adjunto.

El botón antiguo «Lanzar simulación» de Caneco sigue llamando a un servicio simulado que no tiene dirección pública. Su aviso de «resultado no validado» no se puede quitar.

## Qué no hace en este nivel

- No ejecuta Caneco, AutoCAD, ZWCAD ni Menfis. El puente local que lo haría en el PC del ingeniero está diseñado en `docs/local-bridge.md` y no está instalado.
- No crea cuadros ni circuitos nuevos por propuesta. Solo cambia campos de circuitos que ya existen.
- No edita el uso del edificio desde la pantalla.
- No exporta la memoria a Word o PDF.
- No avisa en tiempo real: la pantalla pregunta al servidor cada pocos segundos.
- No mantiene la sección abierta al recargar.
- La vista 3D escala los aparatos con la potencia. No es un modelo BIM.
- El riesgo de las tarjetas lo calcula la pantalla a partir de las incidencias. No está guardado en el servidor.

## Dónde está el detalle

- `EN_QUE_CONSISTE.md`: qué es la aplicación y cómo se recorre.
- `docs/estado-actual.md`: qué está construido y qué está simulado.
- `docs/workspace-ia.md`: contratos, estados, API y ficheros.
- `docs/agentes-y-validacion.md`: la jerarquía y la verificación humana.
- `docs/ciberseguridad.md`: los controles aplicados.
