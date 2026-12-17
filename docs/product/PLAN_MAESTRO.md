# IXENTIA ENGINEERING
## Plan maestro de negocio, producto, arquitectura de microservicios, agentes y desarrollo

**Documento de especificación para Cursor**  
**Fecha de referencia:** 3 de diciembre de 2026  
**Estado:** especificación de producto. El MVP de las fases 0 a 7 está implementado. Encima, en diciembre de 2026, está la capa multiagente: doce departamentos, PEM versionado, orquestador, propuestas de cambio y Workspace IA. El Workspace muestra el expediente en `proyecto.md` y un asistente. Un expediente vacío de pública concurrencia se arranca con las premisas de esa familia; las demás familias no tienen lista todavía. Eso se documenta en `docs/workspace-ia.md`, `docs/estado-actual.md` y `knowledge/guides/patrones_proyectos_tipo.md`, y no es la «Fase 8 — Piloto» de la sección 15 de este plan: el piloto con datos reales y las integraciones reales siguen pendientes. El estado del código está en `docs/estado-actual.md`. La validación humana está en `docs/agentes-y-validacion.md`. Si esta especificación choca con `SECURITY_GUIDELINES.md`, manda la guía de seguridad.  
**Producto:** Ixentia Engineering  
**Repositorio:** https://github.com/Davidgt1/ixentia_engineering.git  
**Nombre técnico del proyecto:** `ixentia_engineering`  
**Posicionamiento:** *Engineering Delivery Intelligence Platform*  
**Despliegue de referencia:** Docker Compose  
**API gateway:** Nginx, único punto expuesto a clientes  
**Seguridad normativa:** `SECURITY_GUIDELINES.md` (OWASP Top 10:2025 + OWASP ASVS nivel 2)

El nombre de trabajo anterior, GridFlow AI, queda sustituido por **Ixentia Engineering**. Contratos, fixtures, imágenes, redes Docker y textos de producto usan este nombre.

---

# 0. Instrucciones fundamentales para Cursor

Lee este documento completo y `SECURITY_GUIDELINES.md`. Respeta ambas especificaciones. Si entran en conflicto, prevalece `SECURITY_GUIDELINES.md`. Construye el producto por fases, con pruebas y documentación. El objetivo es un sistema de microservicios funcional, desplegado en Docker, que pueda evolucionar a un SaaS B2B para ingenierías eléctricas.

La seguridad no es una fase posterior. Una solución funcional que incumple un control de `SECURITY_GUIDELINES.md` no está terminada. Nunca debilitar validación, autenticación, autorización, CSP, rate limit, timeouts, TLS o aislamiento de red para que algo arranque.

## Reglas no negociables

1. **No inventes APIs oficiales de terceros.** Las rutas `/mock/caneco/...`, `/mock/zwcad/...` y `/mock/menfis-go/...` son contratos REST simulados de Ixentia Engineering, no endpoints de los fabricantes.
2. El MVP debe funcionar sin instalar Caneco BT, ZWCAD ni Menfis GO y sin poseer sus licencias.
3. Cada respuesta mock debe incluir `mock: true`, `provider_mode: "MOCK"` o un campo equivalente, además de un aviso de no validez técnica cuando corresponda.
4. Nunca presentes una simulación mock como cálculo de Caneco, plano generado realmente por ZWCAD, presupuesto emitido por Menfis GO, validación normativa ni aprobación de un ingeniero.
5. Mantén los adaptadores desacoplados. En el futuro se sustituirán los mocks por adaptadores de fichero, APIs oficiales o Desktop Agent, sin modificar la lógica de negocio, los agentes ni el frontend.
6. Los resultados técnicos deben ser trazables: datos de entrada, hipótesis, fuente, versión, método, fecha, motor utilizado, advertencias y aprobación humana.
7. Los cambios que modifiquen documentación, dibujos, mediciones, presupuesto, compras o estados de aprobación deben generar auditoría y revisión de permisos.
8. No ejecutes código arbitrario generado por un LLM en el ordenador del cliente. El agente de escritorio debe ejecutar únicamente comandos registrados, validados y permitidos.
9. El LLM nunca firma proyectos, certifica instalaciones, aprueba cálculos críticos ni sustituye al ingeniero responsable.
10. No incluyas normas IEC/UNE/IEEE completas en el repositorio sin licencia. Almacena referencias, metadatos y extractos cuyo uso esté autorizado.
11. **La aplicación es un sistema de microservicios desde el primer entregable.** Cada servicio es un proceso desplegable, con su propia base de datos, su propio usuario de base de datos y su contrato versionado. Nginx es el API gateway y el único proceso con puertos publicados hacia el cliente. Dentro de cada servicio se usa arquitectura hexagonal. Está prohibido compartir tablas entre servicios, hacer joins entre bases de datos o colocar lógica de negocio dentro de Nginx.
12. Añade pruebas unitarias, de integración, de contrato entre servicios y de seguridad desde la primera fase.
13. No exijas una clave de Anthropic para arrancar la aplicación ni ejecutar los tests: debe existir `MockLLMProvider` dentro de `agent-service`.
14. Todos los datos de ejemplo, clientes, proyectos, equipos, cantidades, precios y resultados son ficticios.
15. Cada servicio valida el token, la audiencia (`aud`) y los permisos aunque la petición llegue desde la red Docker interna. La red interna no es una zona de confianza.
16. Denegar por defecto. Un endpoint sin dependencia de autenticación solo existe si es público a propósito y está documentado como tal.
17. Nunca escribas secretos en código, imágenes, `ARG`, `ENV` de Dockerfile ni variables `VITE_*`. Usa variables de entorno con placeholders `CHANGE_ME` y, fuera de local, un gestor de secretos.
18. `SECURITY_GUIDELINES.md` forma parte de la definición de hecho. La checklist de su sección 9 se recorre antes de cerrar cualquier fase.

## Resultado esperado de la primera entrega

Un entorno Docker Compose que permita, atravesando Nginx y varios servicios:

- Crear organizaciones, usuarios y proyectos de ingeniería.
- Cargar documentos.
- Consultar un proyecto eléctrico de ejemplo.
- Ejecutar agentes sobre documentos y datos mock.
- Consumir las tres APIs mock desde `integration-service`, sin exponer el mock al público.
- Generar un borrador de unifilar simulado.
- Generar y consultar un presupuesto mock.
- Exportar e importar ficheros de prueba.
- Consultar alertas, trazabilidad y aprobaciones.
- Demostrar un flujo de extremo a extremo sin instalar los programas comerciales.
- Comprobar que solo Nginx publica puertos, que cada servicio tiene su base de datos y que las peticiones sin token válido reciben 401.

---

# 1. Visión ejecutiva

Ixentia Engineering es un SaaS B2B para ingenierías eléctricas, empresas de ingeniería y equipos de proyectos que necesitan coordinar diseño, cálculo, planos, requisitos, documentación, mediciones, presupuestos, proveedores, revisiones y cambios.

La tesis del producto:

> **No reemplazamos sus herramientas. Nos convertimos en la capa de inteligencia que las conecta.**

Ixentia Engineering no pretende ser otro Caneco, otro ZWCAD ni otro Menfis GO. Pretende conectar el trabajo que se realiza entre esas herramientas y reducir la repetición manual, las inconsistencias documentales, el retrabajo y la pérdida de trazabilidad.

## 1.1 Problema que resuelve

Una ingeniería eléctrica suele repartir la información entre software de cálculo eléctrico, CAD y planos, hojas de cálculo, procesadores de texto, PDFs de pliegos y fichas, programas de mediciones y presupuestos, correos electrónicos y carpetas compartidas.

Los problemas habituales son:
- Reintroducir los mismos datos en varios programas.
- No saber qué documentos están afectados por un cambio.
- Tener diferencias entre memoria, planos, cálculos, listados y presupuesto.
- Preparar expedientes y respuestas a observaciones manualmente.
- Comparar fichas y ofertas de proveedores de forma repetitiva.
- Perder contexto cuando se cambia de versión de un documento.
- No tener una visión común y trazable del proyecto.
- Detectar errores tarde, cuando ya han provocado revisiones o retrabajo.

## 1.2 Propuesta de valor

Ixentia Engineering ayuda a:
- Entender pliegos y extraer requisitos verificables.
- Relacionar requisitos, circuitos, cuadros, equipos y entregables.
- Preparar datos para herramientas de ingeniería.
- Analizar y comparar resultados importados desde software especializado.
- Generar borradores de documentación y dibujos.
- Comparar mediciones, presupuestos y ofertas.
- Identificar inconsistencias entre fuentes.
- Analizar el impacto de revisiones y cambios.
- Mantener evidencias, historial y aprobación humana.

No prometer que Ixentia Engineering acorta directamente los plazos oficiales de permisos, fabrica equipos o controla físicamente instalaciones.

## 1.3 Cliente objetivo inicial

**ICP recomendado para el MVP:**
- Ingenierías eléctricas pequeñas y medianas.
- Empresas que desarrollan proyectos de instalaciones BT/MT.
- Oficinas técnicas que producen memorias, cálculos, planos y presupuestos.
- Equipos de 3 a 50 profesionales como hipótesis inicial que debe validarse.
- Organizaciones que utilizan varios programas y Office, y sufren duplicidad de información.

**Usuarios:** ingeniero responsable/director técnico, ingeniero de diseño, ingeniero de cálculo, delineante CAD, técnico de mediciones y presupuestos, responsable de compras, project manager, responsable documental/QA y administrador de organización.

**Comprador económico:** socio, gerente, director técnico o responsable de operaciones.

## 1.4 Cómo se venderá

No vender RAG, MCP, LangGraph ni Skills. Vender:
- Menos horas de revisión documental.
- Menos errores de transcripción.
- Más trazabilidad de requisitos.
- Mejor control de versiones.
- Menos inconsistencias antes de emitir un expediente.
- Comparativas de ofertas más rápidas.
- Detección temprana del impacto de cambios.

Indicadores de valor:
- Horas para revisar un expediente.
- Tiempo de preparación de un paquete documental.
- Porcentaje de requisitos trazados.
- Inconsistencias detectadas antes de emisión.
- Tiempo de respuesta a observaciones.
- Cambios que afectan a documentos, compras o planificación y que se identifican a tiempo.

## 1.5 Hipótesis comerciales que deben validarse

No presentar estas hipótesis como datos de mercado:
- Suscripción SaaS por empresa, usuarios y proyectos activos.
- Planes Starter / Team / Business / Enterprise.
- Cuota de implantación para conectores, migración y configuración.
- Piloto pagado con una ingeniería.
- Venta inicial de un módulo de calidad documental y control de revisiones.

Antes de fijar precios, entrevistar al menos 15 ingenierías, conseguir documentos reales anonimizados con permiso y medir el ahorro de tiempo en un flujo real.

---

# 2. Alcance y estrategia de producto

## 2.1 Primera cuña de producto

El MVP será **Engineering Quality & Revision Copilot**. No construir todo el departamento virtual como si fuese una ingeniería autónoma desde el primer sprint. Empezar por tres capacidades:

1. **Project Intelligence:** ingesta documental, clasificación, metadatos, revisiones, requisitos y relaciones.
2. **Technical Document QA:** coherencia entre memoria, cálculos importados, planos, listas de equipos, fichas y presupuesto.
3. **Revision & Review Manager:** comparación de versiones, impacto potencial, comentarios, responsables, tareas y evidencias de cierre.

Los demás agentes se irán incorporando sobre los mismos servicios.

## 2.2 Primera demo vertical

Proyecto ficticio: instalación eléctrica BT de un edificio de oficinas.

Entradas:
- Pliego técnico.
- Memoria descriptiva.
- Listado de cargas.
- Datos de cuadros y circuitos.
- PDF de un plano unifilar.
- Fichas técnicas de protecciones y equipos.
- Tabla Excel de mediciones.
- Presupuesto inicial.

Salidas:
- Registro de requisitos con documento/página de origen.
- Registro de cuadros, circuitos y equipos.
- Matriz requisito-entregable-evidencia.
- Lista de datos incompletos.
- Informe de incoherencias.
- Propuesta de revisión del unifilar (borrador mock).
- Presupuesto de prueba y BC3 mock.
- Informe de revisión con evidencias y aprobaciones pendientes.

## 2.3 Fuera de alcance de la primera versión

- Sustituir Caneco como motor profesional de cálculo.
- Sustituir ZWCAD como CAD.
- Sustituir Menfis GO como gestor profesional de presupuestos.
- Firma o visado de proyectos.
- Aprobación autónoma de cálculos críticos.
- Presentación automática de expedientes a organismos.
- Control de equipos físicos o instalaciones en explotación.
- Automatizaciones que incumplan las licencias de software.
- Entrenamiento de un modelo fundacional propio.
- Integraciones reales con software que no se hayan documentado y autorizado.
- Kubernetes como requisito de desarrollo o de la primera instalación.
- Un segundo gateway de aplicación detrás de Nginx.

---

# 3. Herramientas externas seleccionadas y estrategia realista de integración

La integración se desarrollará primero con contratos mock de Ixentia Engineering y posteriormente mediante formatos de intercambio o interfaces oficiales confirmadas. El único servicio que habla con los adaptadores de fabricante es `integration-service`. El resto de servicios consumen el modelo canónico, nunca el formato del fabricante.

## 3.1 Caneco BT

**Papel:** software especializado para diseño, cálculo y documentación de instalaciones eléctricas BT.

**Datos de dominio que Ixentia Engineering debe manejar:** proyecto, sistema de alimentación, cuadros, suministros, circuitos, cargas, tensión y número de fases, potencia y factor de potencia, longitudes, material de conductor, aislamiento, método de instalación, temperatura y agrupamiento, protecciones, datos de cortocircuito, resultados, advertencias, documentos exportados, revisión y fecha de cálculo.

**Estrategia de integración:**
1. Fase mock: REST mock de este paquete, accesible solo desde la red interna `vendors`.
2. Primera integración real: estudiar importación/exportación mediante formatos de texto, Excel/CSV/XML/ASCII y exportaciones gráficas que soporte la versión y los módulos contratados.
3. Investigar con ALPI la existencia de SDK, interfaz automatizable o servicio API disponible para el producto/versión concretos.
4. Implementar un Desktop Adapter Windows cuando el fabricante confirme el método autorizado.
5. Conservar fichero original, mapping, errores, warnings y resultado importado.

La documentación de Caneco BT ha descrito importación/exportación de datos de texto y exportación gráfica DXF; una matriz de versiones del fabricante diferencia opciones/módulos de importación y exportación. Esto no demuestra una API REST pública universal. Comprobar versión, licencia y módulos reales antes de integrar.

Referencias públicas:
- ALPI: https://es.alpi-software.com/
- Manual de referencia Caneco BT: https://en.alpi-software.com/sites/default/files/files/logiciels/manuels/ENG-ReferenceManual-CanecoBT-55-INT.pdf
- Matriz de versiones y opciones: https://es.alpi-software.com/sites/default/files/files/logiciels/pdf/esp-versions_caneco_bt.pdf

## 3.2 ZWCAD

**Papel:** dibujo CAD, revisión de dibujos DWG/DXF, organización de capas, bloques, atributos y preparación de unifilares.

**Datos que Ixentia Engineering debe manejar:** Drawing y DrawingRevision, Layout, Layer, BlockDefinition, BlockReference, Entity, Attribute, ElectricalSymbol, CircuitReference, DrawingIssue, ExportJob y ValidationReport.

**Estrategia de integración:**
1. Fase mock: API REST simulada de Ixentia Engineering, JSON de entidades y DXF ASCII de demostración.
2. Fase real: Desktop Agent Windows.
3. Utilizar interfaces documentadas por ZWSOFT, como LISP, VBA, COM, ZRX/C++ y .NET, según versión y licencia disponibles.
4. Enviar al CAD una orden permitida y parametrizada, no código libre generado por el LLM.
5. Leer metadatos y resultados generados.
6. Guardar revisión de origen, revisión de salida, hash de archivo y diff cuando sea posible.

No afirmar que ZWCAD dispone de un servidor REST de fabricante: la REST API de los mocks es una fachada propia de Ixentia Engineering.

Documentación oficial de desarrollo:
- https://www.zwsoft.com/support/zwcad-devdoc
- Descarga / prueba: https://www.zwsoft.com/es/product/zwcad/download

## 3.3 Menfis GO

**Papel:** presupuestos, mediciones, certificaciones, pliegos, bases de precios, catálogos, recursos y gestión asociada a presupuestos.

**Importante:** el producto objetivo de este proyecto es **Menfis GO**. No sustituir el nombre por Menfis 10. Son productos/versiones que deben diferenciarse al negociar y diseñar conectores.

**Datos que Ixentia Engineering debe manejar:** Budget, BudgetRevision, Chapter, Concept/Item, Resource, Price, Unit, Quantity, MeasurementLine, Decomposition, Supplier, Certification, Scope/PricingArea, Tax/IndirectCost e ImportExportJob.

**Estrategia de integración:**
1. Fase mock: REST mock de Ixentia Engineering.
2. Primera integración real: exportar/importar BC3 y ficheros Excel.
3. Conservar el BC3 original y versión declarada del formato.
4. Mapear capítulos, partidas, descomposiciones, unidades y líneas de medición a un modelo canónico de Ixentia Engineering.
5. Confirmar con Prosoft qué interfaces de automatización o integración adicional existen.
6. No suponer API REST pública ni acceso directo a la base de datos de Menfis GO.

El folleto del fabricante describe Menfis GO como solución colaborativa de presupuestos, mediciones, certificaciones y pliegos, con importación/exportación BC3 y presupuestos desde Excel. También describe funciones multiusuario y multiempresa.

Referencias:
- Menfis GO (fabricante): https://prosoft.es/pdfs/menfisgo.pdf
- Página del software: https://mundomenfis.com/ (confirmar disponibilidad y datos de producto con el proveedor).

## 3.4 BC3 / FIEBDC

BC3 será un formato neutral prioritario para el servicio de presupuestos.
- El estándar vigente identificado por FIEBDC es FIEBDC-3/2024.
- El estándar busca intercambiar información de bases de datos, obras, presupuestos y certificaciones.
- FIEBDC publica un chequeador BC3 gratuito.
- No asumir que una exportación mock es un BC3 conforme.
- La implementación debe tener pruebas de parseo/exportación y validar archivos reales con la especificación y el chequeador oficial.

Referencias:
- Formato FIEBDC: https://www.fiebdc.es/formato-fiebdc/
- Especificación FIEBDC-3/2024: https://www.fiebdc.es/web2/datos/uploads/Formato-FIEBDC-3-2024.pdf

## 3.5 Office y PDF

- Excel: `openpyxl` para XLSX, `pandas` para análisis/tablas.
- Word: `python-docx` para DOCX.
- PDF: `PyMuPDF` y `pypdf`; `Docling` cuando sea necesaria extracción estructurada compleja.
- OCR: proveedor cloud o motor local aislado, configurable por organización.
- Nunca interpretar un documento no confiable como instrucciones del sistema de IA.

No exigir Microsoft Office instalado en el servidor para generar XLSX/DOCX/PDF básicos con librerías. La compatibilidad con macros, formatos complejos y renderizado exacto debe tratarse por separado. El parseo vive en `document-service` y en los workers de ese mismo servicio.

---

# 4. Principios de arquitectura

## 4.1 Decisión de arquitectura

Ixentia Engineering se construye y se despliega como **microservicios**. Cada capacidad de negocio es un servicio FastAPI independiente, con su base de datos, su usuario de base de datos, su Dockerfile y su contrato OpenAPI.

Nginx es el **API gateway**. Termina TLS de cara al cliente, aplica cabeceras de seguridad, límite de tamaño y rate limiting, sirve el frontend y enruta `/api/v1/...` al servicio dueño de ese recurso. Nginx no contiene reglas de negocio, no valida el dominio eléctrico y no consulta bases de datos.

El navegador y el Desktop Agent solo hablan con Nginx. Los servicios se llaman entre sí por la red interna, con TLS, timeout, reintentos acotados y circuit breaker. Cada llamada interna lleva un token con `aud` del servicio destino.

## 4.2 Mapa de servicios

```text
                         Cliente (navegador / Desktop Agent)
                                      |
                               TLS 443 / 80→443
                                      |
                         +------------Nginx API gateway------------+
                         |  cabeceras, rate limit, CSP, enrutado   |
                         |  estáticos del frontend React           |
                         +----+----+----+----+----+----+----+------+
                              |    |    |    |    |    |    |
        +---------------------+    |    |    |    |    |    +------------------+
        |            +-----------+ |    |    |    |    +-----------+           |
        v            v           v v    v    v    v                v           v
   identity     project     document engineering budget        quality      agent
   -service     -service    -service  -service   -service      -service    -service
        |            |           |        |          |             |           |
        |            |           |        |          |             |           |
        +------------+-----------+--------+----------+-------------+-----------+
                                      |
                               red app (TLS)
                                      |
              +-----------------------+------------------------+
              |                       |                        |
        integration-service     audit-service         notification-service
              |
         red vendors
              |
        mock-vendor-service
        (Caneco / ZWCAD / Menfis GO)

Datos, sin puerto publicado al host:
  Postgres (una base y un rol por servicio) · Redis · RabbitMQ · MinIO
```

| Servicio | Responsabilidad | Datos que posee |
|---|---|---|
| `nginx` | API gateway, TLS, CSP, HSTS, rate limit, estáticos, enrutado | Ninguno |
| `identity-service` | Login, sesiones cookie, organizaciones, usuarios, membresías, RBAC, emisión y canje de JWT | `identity_db` |
| `project-service` | Proyectos, cuadros, circuitos, equipos, entregables | `project_db` |
| `document-service` | Documentos, versiones, extracción, chunking, embeddings, object storage | `document_db` + bucket MinIO |
| `engineering-service` | CalculationRun, planos, revisiones de plano, modelo lógico de unifilar | `engineering_db` |
| `budget-service` | Presupuestos, capítulos, partidas, mediciones, BC3 y CSV | `budget_db` |
| `quality-service` | Requisitos, incidencias, cambios, aprobaciones, matriz de evidencias | `quality_db` |
| `agent-service` | Agentes, Skills, LLMProvider, AgentRun, herramientas allowlisted | `agent_db` |
| `integration-service` | Conexiones de fabricante, jobs de importación/exportación, adaptadores | `integration_db` |
| `mock-vendor-service` | Contratos mock de Caneco, ZWCAD y Menfis GO | Sin datos de cliente; solo fixtures |
| `audit-service` | Registro inmutable de auditoría recibido por eventos | `audit_db` |
| `notification-service` | Avisos in-app a usuarios | `notification_db` |

Workers de larga duración (`document-worker`, `agent-worker`) son el mismo servicio con otro comando de arranque. Comparten la base de su servicio. No son un bounded context nuevo.

`desktop-agent` es un cliente Windows externo. Se conecta solo a Nginx por HTTPS. No forma parte de la red Docker del servidor.

## 4.3 Redes Docker

Tres redes. Un contenedor solo se une a las redes que necesita.

| Red | Quién está | Qué no está |
|---|---|---|
| `edge` | Nginx. Únicos puertos publicados del stack: 80 y 443 | Servicios de negocio, bases de datos, broker, MinIO, mocks |
| `app` | Nginx y todos los servicios de negocio, con TLS interno | Postgres, Redis, RabbitMQ, MinIO, mock-vendor |
| `data` | Cada servicio y solo el almacén que le corresponde | Nginx y el cliente |
| `vendors` | `integration-service` y `mock-vendor-service` | El resto de servicios y Nginx |

Reglas de red:
- Ningún servicio de negocio publica puertos en el host en el compose por defecto.
- Postgres, Redis, RabbitMQ y MinIO no tienen puerto publicado. Solo son alcanzables en `data`.
- `mock-vendor-service` no tiene ruta en Nginx.
- MinIO solo acepta credenciales de `document-service`.
- Cada base PostgreSQL solo acepta el rol de su servicio, sin permiso `CREATEDB`, `CREATEROLE` ni acceso a las demás bases.
- Un perfil Compose `dev-tools`, desactivado por defecto, puede publicar el mock y las herramientas de administración únicamente en `127.0.0.1`. Nunca en `0.0.0.0`. Ese perfil no se usa en un entorno compartido.

## 4.4 Comunicación entre servicios

**Síncrona.** HTTP interno con TLS. Cada cliente usa timeout explícito, reintentos con backoff solo en operaciones idempotentes y circuit breaker. Si la dependencia falla, la operación se deniega. Nunca se asume éxito.

**Asíncrona.** RabbitMQ con autenticación y TLS. Cada mensaje se valida con Pydantic (`extra="forbid"`) igual que una petición HTTP. El productor escribe el evento en la misma transacción de negocio mediante outbox y un publicador dedicado lo envía al broker.

Sobre del evento:

```json
{
  "event_id": "uuid",
  "event_type": "document.document.processed",
  "event_version": 1,
  "occurred_at": "2026-12-03T00:00:00Z",
  "tenant_id": "uuid",
  "actor_id": "uuid",
  "correlation_id": "uuid",
  "producer": "document-service",
  "payload": {}
}
```

Los consumidores son idempotentes por `event_id`. No hay transacciones distribuidas ni joins entre bases.

Eventos iniciales:
- `identity.organization.created`
- `project.project.created`
- `document.document.uploaded`
- `document.document.processed`
- `document.document.failed`
- `quality.requirement.proposed`
- `engineering.calculation.recorded`
- `engineering.drawing.drafted`
- `budget.budget.imported`
- `quality.issue.opened`
- `quality.approval.recorded`
- `integration.job.finished`
- `audit.action.recorded` lo emite cada servicio cuando una acción debe auditarse; `audit-service` es el único que persiste el histórico consultable.

## 4.5 Identidad de las llamadas

- El navegador autentica con cookie `HttpOnly; Secure; SameSite=Strict` emitida por `identity-service` a través de Nginx. Las peticiones que modifican estado llevan token CSRF.
- Nginx reenvía la cookie al servicio dueño de la ruta. No inventa identidad en cabeceras.
- La identidad de usuario sale del token, nunca de un parámetro, del body ni de `X-User-Id` / `X-Tenant-Id`.
- Firma asimétrica RS256. Solo `identity-service` posee la clave privada. El resto embebe o monta únicamente la clave pública.
- Access token de 5 a 15 minutos. Refresh token rotativo, de un solo uso y revocable, guardado en cookie aparte.
- Claims obligatorias: `exp`, `iss`, `aud`, `sub`, más `tenant_id`.
- `aud` es el servicio destino (`identity-service`, `project-service`, etc.). Un token de `project-service` no sirve para `document-service`.
- Cuando un servicio llama a otro en nombre del usuario, pide a `identity-service` un canje de token: entrega el token recibido y obtiene uno de vida corta con el `aud` del destino y el mismo `sub` y `tenant_id`.
- Las llamadas de sistema (publicador de outbox, health interno) usan un token de servicio con `aud` específico y sin privilegio de usuario final.
- Algoritmo fijado en el verificador. Queda prohibido `algorithms=["none"]`, `verify_signature: False` y aceptar el algoritmo que indique la cabecera del token.

## 4.6 Enrutado público de Nginx

| Ruta pública | Upstream interno |
|---|---|
| `/` | estáticos del frontend |
| `/api/v1/auth/` | `identity-service` |
| `/api/v1/organizations/`, `/api/v1/users/` | `identity-service` |
| `/api/v1/projects/` | `project-service` |
| `/api/v1/documents/` | `document-service` |
| `/api/v1/engineering/`, `/api/v1/calculations/`, `/api/v1/drawings/` | `engineering-service` |
| `/api/v1/budgets/` | `budget-service` |
| `/api/v1/requirements/`, `/api/v1/issues/`, `/api/v1/changes/`, `/api/v1/approvals/` | `quality-service` |
| `/api/v1/agents/`, `/api/v1/skills/` | `agent-service` |
| `/api/v1/integrations/` | `integration-service` |
| `/api/v1/audit/` | `audit-service` |
| `/api/v1/notifications/` | `notification-service` |

`/api/v1/auth/login`, registro, recuperación y verificación de códigos usan una zona de rate limit más estricta que el resto de la API. El cuerpo por defecto se limita a 5 MB. La ruta de subida documental puede elevar el límite de forma explícita y acotada (25 MB) porque el producto recibe PDF y planos; `document-service` vuelve a validar tamaño, extensión y magic bytes.

Nginx elimina cabeceras que revelen tecnología, oculta el número de versión (`server_tokens off`) y genera o propaga `X-Request-ID`. Todos los servicios lo copian a logs y a la siguiente llamada.

La documentación interactiva de FastAPI (`/docs`, `/redoc`, `/openapi.json`) permanece desactivada cuando `ENV=prod`. En desarrollo solo es alcanzable por la red interna o por el perfil `dev-tools` en localhost.

## 4.7 Arquitectura hexagonal dentro de cada servicio

Cada servicio separa:
- `domain/`: entidades, value objects, reglas y eventos.
- `application/`: casos de uso, DTOs y puertos.
- `infrastructure/`: SQLAlchemy, repositorios, clientes HTTP, storage y colas.
- `presentation/`: routers FastAPI, request/response.
- `tests/`: dominio, casos de uso, adaptadores, contrato y seguridad.

La lógica de ingeniería y de proyectos no puede residir dentro de routers HTTP, dentro de los prompts ni dentro de Nginx.

Los paquetes compartidos del monorepo (`contracts`, `engineering-models`, `auth-client`, `observability`, `service-sdk`) son librerías sin acceso a datos. Un servicio no importa el código de dominio de otro servicio.

## 4.8 Lecturas entre servicios

El servicio dueño es la única fuente de verdad de sus entidades. Los demás guardan identificadores y, cuando necesitan leer, llaman al dueño o mantienen una proyección construida por eventos. Esa proyección se marca con la versión del evento y se puede reconstruir. No se copia la base de otro servicio.

PostgreSQL con claves foráneas es suficiente dentro de la base de un servicio. `document-service` añade `pgvector` en su propia base. No introducir Neo4j hasta que el grafo relacional de un servicio se vuelva insuficiente.

---

# 5. Estructura de repositorio objetivo

El remoto de este repositorio es `https://github.com/Davidgt1/ixentia_engineering.git`.

```text
ixentia-engineering/
├── apps/
│   ├── web/src/
│   ├── identity-service/app/
│   ├── project-service/app/
│   ├── document-service/app/
│   ├── engineering-service/app/
│   ├── budget-service/app/
│   ├── quality-service/app/
│   ├── agent-service/app/
│   ├── integration-service/app/
│   ├── audit-service/app/
│   ├── notification-service/app/
│   ├── mock-vendor-service/app/
│   └── desktop-agent/
│       ├── src/ adapters/ policies/ tests/
├── packages/
│   ├── contracts/              # OpenAPI y esquemas de eventos por servicio
│   ├── engineering-models/     # modelo canónico, sin I/O
│   ├── document-parsers/
│   ├── auth-client/            # verificación RS256, solo clave pública
│   ├── observability/          # logs JSON, X-Request-ID
│   └── service-sdk/            # timeout, retry, circuit breaker, outbox
├── skills/
│   ├── chief-engineer/ requirements-engineer/ electrical-design/
│   ├── electrical-calculation/ caneco-bt/ cad-unifilar/ zwcad/
│   ├── measurement-engineer/ menfis-go/ budget-engineer/
│   ├── technical-qa/ revision-impact/ procurement/
│   ├── documentation/ electrical-standards/
├── infra/
│   ├── nginx/                  # gateway, proxy_common.conf, TLS
│   ├── docker/                 # Dockerfiles de referencia
│   ├── postgres/init/          # una base y un rol por servicio
│   ├── tls/                    # material de CA interna, fuera de git
│   └── scripts/
├── docs/architecture/ adr/ api/ security/ product/
├── docker-compose.yml
├── docker-compose.override.yml
├── .env.example
├── SECURITY_GUIDELINES.md
└── README.md
```

Cada servicio Python repite la estructura hexagonal de la sección 4.7. Los contratos mock de fabricante viven dentro de `mock-vendor-service`:

```text
apps/mock-vendor-service/
├── caneco_bt/openapi.yaml
├── zwcad/openapi.yaml
├── menfis_go/openapi.yaml
└── fixtures/
```

---

# 6. Modelo de dominio común de ingeniería

No permitir que el dominio de Ixentia Engineering copie directamente el formato de un fabricante. Definir un modelo canónico neutral en `packages/engineering-models` y adaptadores, dentro de `integration-service`, que hagan el mapping.

Cada entidad tiene un único servicio dueño, indicado debajo. Los identificadores que cruzan servicios son referencias opacas, no claves foráneas entre bases.

## 6.1 Entidades fundamentales

### Organization — `identity-service`
`id`, `name`, `tenant_key`, `subscription_plan`, `settings`, `created_at`.

### User / Membership — `identity-service`
`id`, `email`, `display_name`, `organization_id`, `role`, `project_permissions`.

### Project — `project-service`
`id`, `organization_id`, `code`, `name`, `client_id`, `project_type`, `country`, `region`, `status`, `revision`, `created_at`, `updated_at`.

### Document — `document-service`
`id`, `project_id`, `document_type`, `file_name`, `mime_type`, `storage_key`, `sha256`, `revision`, `source_system`, `classification_status`, `extraction_status`, `access_policy`, `created_by`, `created_at`.

### Requirement — `quality-service`
`id`, `project_id`, `code`, `description`, `category`, `source_document_id`, `source_page`, `source_quote`, `criticality`, `verification_method`, `status`, `responsible_id`, `evidence_document_ids`.

### Deliverable — `project-service`
`id`, `project_id`, `code`, `name`, `discipline`, `revision`, `status`, `owner_id`, `document_id`, `related_requirement_ids`.

### Asset / Equipment — `project-service`
`id`, `project_id`, `tag`, `asset_type`, `manufacturer`, `model`, `properties_json`, `source_document_id`, `revision`.

### ElectricalBoard — `project-service`
`id`, `project_id`, `tag`, `name`, `voltage_v`, `phases`, `earthing_system`, `source_system`, `external_id`.

### Circuit — `project-service`
`id`, `board_id`, `project_id`, `tag`, `description`, `load_type`, `voltage_v`, `phases`, `power_w`, `power_factor`, `length_m`, `conductor_material`, `insulation`, `installation_method`, `design_input_status`, `external_id`.

### CalculationRun — `engineering-service`
`id`, `project_id`, `circuit_ids`, `engine_name`, `engine_version`, `provider_mode` (`MOCK`, `FILE_IMPORT`, `VENDOR_DESKTOP`, `VENDOR_API`), `input_snapshot`, `results_json`, `warnings`, `assumptions`, `is_engineering_validated`, `approved_by`, `created_at`.

### Drawing / DrawingRevision — `engineering-service`
`id`, `project_id`, `drawing_number`, `title`, `file_document_id`, `revision`, `source_system`, `external_id`, `status`, `validation_report`.

### Budget / BudgetChapter / BudgetItem / MeasurementLine — `budget-service`
Usar entidad neutral para presupuesto: código de capítulo/partida, descripción, unidad, cantidad, precio unitario, importe, recursos/descomposición, líneas de medición, fase/certificación, ámbito/moneda, impuestos y costes indirectos, `source_system` y `external_id`.

### Issue — `quality-service`
`id`, `project_id`, `source_document_id`, `source_page`, `issue_type`, `severity`, `description`, `affected_entity_type`, `affected_entity_id`, `evidence`, `status`, `assigned_to`, `due_date`, `resolution_evidence`.

### Change — `quality-service`
`id`, `project_id`, `origin`, `description`, `old_revision`, `new_revision`, `affected_requirement_ids`, `affected_deliverable_ids`, `affected_asset_ids`, `affected_budget_item_ids`, `impact_level`, `status`, `approved_by`.

### IntegrationConnection — `integration-service`
`id`, `organization_id`, `provider`, `provider_mode`, `connection_status`, `configuration`, `credential_reference`, `last_sync_at`.

### AgentRun / AgentFinding — `agent-service`
### Approval — `quality-service`
### AuditEvent — `audit-service`
Mantener registro completo de cada ejecución, hallazgo, aprobación y acción. `agent-service` guarda el detalle técnico de la ejecución. `quality-service` guarda la decisión humana. `audit-service` guarda el hecho auditable, incluidos los de los demás servicios.

## 6.2 Relaciones clave

```text
Project                         (project-service)
 ├── Documents                  (document-service, referencia project_id)
 ├── Requirements               (quality-service)
 │     └── Evidence Documents   (referencias a document-service)
 ├── Deliverables               (project-service)
 ├── Boards ── Circuits         (project-service)
 │     └── CalculationRuns      (engineering-service)
 ├── Drawings ── DrawingRevisions (engineering-service)
 ├── Assets / Equipment         (project-service)
 ├── Budgets ── Chapters ── Items ── MeasurementLines (budget-service)
 ├── Issues                     (quality-service)
 ├── Changes                    (quality-service)
 ├── AgentRuns                  (agent-service)
 ├── Approvals                  (quality-service)
 └── AuditEvents                (audit-service)
```

Las líneas de este árbol son referencias de negocio, no claves foráneas entre bases de datos.

---

# 7. Arquitectura de IA: Claude, Skills y agentes

Todo el runtime de IA vive en `agent-service`. Los demás servicios exponen herramientas internas con la misma autorización que un endpoint público. El modelo no recibe un cliente de base de datos ni un shell.

## 7.1 Conceptos que deben mantenerse separados

- **Modelo:** Claude u otro proveedor LLM. Produce lenguaje, razonamiento y selección de herramientas.
- **Skill:** paquete de instrucciones, procedimientos, referencias y scripts. Explica cómo debe realizarse una tarea.
- **Agente:** trabajador virtual con rol, objetivo, tools permitidas, permisos, memoria de ejecución y política de escalado.
- **Tool / MCP:** interfaz para consultar o ejecutar capacidades externas.
- **RAG:** recuperación de conocimiento autorizado y contextual, ejecutada por `document-service` con filtro de tenant previo a la búsqueda.
- **Rules Engine:** validaciones deterministas versionadas, en el servicio dueño del dato que evalúan.
- **Human approval:** decisión de una persona con permisos suficientes, persistida por `quality-service`.

No crear un LLM diferente para cada agente. Crear configuraciones de agentes sobre un `LLMProvider` común.

## 7.2 Agentes del departamento

### 1. Chief Engineer / Orchestrator
Recibe el objetivo, divide el trabajo, selecciona agentes y Skills, controla dependencias, reúne hallazgos, detecta conflictos, solicita aprobación humana. No toma decisiones reservadas al ingeniero responsable.

### 2. Requirements Engineer
Lee pliegos, contratos y documentación; extrae requisitos; conserva fuente, página, cita y versión; clasifica requisitos; relaciona requisito con entregable y evidencia.

### 3. Electrical Design Engineer
Estructura datos de cargas, cuadros y circuitos; propone opciones y explica supuestos; señala datos ausentes; no declara un diseño como aprobado sin cálculo y revisión.

### 4. Electrical Calculation Engineer
Prepara datos de entrada; invoca adaptador de cálculo permitido; importa resultados de Caneco cuando estén disponibles; comprueba integridad, unidades y advertencias; separa resultado mock, estimación, salida real de software y resultado revisado por persona. Nunca inventa resultados de cortocircuito, selectividad, puesta a tierra, caída de tensión ni dimensionamiento.

### 5. CAD / Unifilar Engineer
Construye modelo lógico de unifilar; mapea símbolos, bloques, capas, atributos y circuitos; pide generación al adaptador ZWCAD; compara referencias con datos de circuitos; produce borrador y reporte QA. No ejecuta scripts libres del LLM dentro de ZWCAD.

### 6. Measurement Engineer
Extrae cantidades y líneas de medición; relaciona mediciones con planos, partidas y equipos; conserva método y fuente; detecta mediciones sin respaldo.

### 7. Cost / Budget Engineer
Estructura capítulos, conceptos, unidades, precios y descomposiciones; compara alternativas; genera presupuesto canónico de Ixentia Engineering; exporta/importa BC3 y Excel. No inventa precios: usa fuente, fecha y ámbito.

### 8. Technical QA Engineer
Cruza memoria, requisitos, planos, cálculos, circuitos, cuadros, fichas y presupuesto; detecta conflictos; clasifica severidad; adjunta evidencias; propone correcciones, nunca aprueba las propias correcciones.

### 9. Revision Impact Engineer
Compara revisiones; propaga cambios por relaciones conocidas; identifica documentos, circuitos, cálculos, compras, partidas y entregables potencialmente afectados; distingue impacto confirmado de impacto inferido.

### 10. Procurement Engineer
Extrae datos de ofertas y fichas; compara características con requisitos; detecta desviaciones y documentación pendiente; no recomienda adjudicar sin aprobación.

### 11. Documentation Engineer
Prepara memorias, informes, anexos, tablas y paquetes PDF/DOCX/XLSX; inserta fuente, revisión y estado; genera borradores, no documentos firmados.

### 12. Electrical Standards Engineer
Recupera normas, reglamentos, especificaciones y manuales autorizados; filtra por país, región, tipo de proyecto, fecha y versión; advierte cuando falta certeza de vigencia/aplicabilidad; no copia normativa protegida fuera de derechos autorizados.

### 13. Permits & Approvals Engineer
Prepara checklists por organismo y tipo de proyecto; controla requisitos documentales y estados; prepara respuestas a observaciones; no presenta expedientes oficialmente sin confirmación y aprobación.

### 14. Project Controls Engineer
Relaciona entregables, aprobaciones, compras y cronograma; señala riesgos de dependencias y ruta crítica; no inventa fechas ni estados.

## 7.3 Contrato de cada agente

Cada agente debe tener configuración:
- `agent_id`, `name`, `description`, `role`.
- `system_policy`.
- `skill_ids`.
- `allowed_tools`.
- `read_scopes`, `write_scopes`.
- `approval_policy`.
- `output_schema`.
- `model_provider`, `model_id`.
- `temperature`, `max_steps`, `timeout_seconds`, `active`, `version`.

Todas las salidas deben ser JSON estructurado con:
- `summary`
- `findings[]`
- `evidence[]`
- `assumptions[]`
- `missing_information[]`
- `risks[]`
- `recommended_actions[]`
- `approval_required`
- `confidence`
- `provider_mode`
- `created_at`

No aceptar `confidence` como sustituto de evidencia. La salida del modelo es entrada no confiable: se valida con Pydantic antes de persistirla o de invocar una herramienta. Las herramientas del agente llevan los mismos controles de autorización que el usuario que inició la ejecución y el mismo `tenant_id`. Una herramienta de escritura exige aprobación humana previa registrada en `quality-service`.

## 7.4 Skills

Crear Skills estándar por carpeta:
- `skills/<skill-id>/SKILL.md`
- `references/`
- `scripts/` cuando haya scripts reproducibles
- `examples/`
- `tests/` para validar outputs o scripts

Cada `SKILL.md` debe incluir nombre y descripción en frontmatter YAML, rol, alcance, precondiciones, procedimiento, datos necesarios, herramientas permitidas, formato de salida, criterios de calidad, límites, abstención, escalado a humano y ejemplos.

Skills iniciales: `chief-engineer`, `requirements-engineer`, `electrical-design`, `electrical-calculation`, `caneco-bt`, `cad-unifilar`, `zwcad`, `measurement-engineer`, `menfis-go`, `budget-engineer`, `technical-qa`, `revision-impact`, `procurement`, `documentation`, `electrical-standards`.

No añadir todos los manuales a cada prompt. Usar carga progresiva: metadatos para descubrir Skill y recursos bajo demanda. Los scripts de una Skill no reciben datos de usuario en `eval`, `exec`, `shell=True` ni plantillas construidas con ese texto.

## 7.5 Claude como proveedor de IA

Definir interfaces `LLMProvider`, `AgentRuntime`, `SkillRepository`, `ToolRegistry` y `PromptVersionRepository` dentro de `agent-service`.

Implementar inicialmente:
- `ClaudeProvider` mediante API oficial.
- `MockLLMProvider` para tests, UI y desarrollo sin API key.
- Posibilidad futura de añadir otros proveedores.

La llamada saliente al proveedor LLM usa lista blanca de hosts, timeout explícito y `follow_redirects=False`. No se incluyen secretos ni datos de otros tenants en el prompt. La integración de Agent Skills en Claude API tiene requisitos propios (por ejemplo, contenedor de ejecución de código para Skills). No asumir que una carpeta `SKILL.md` se ejecuta automáticamente por el mero hecho de enviar texto a Messages API. Implementar el mecanismo vigente detrás de `SkillRuntime`.

Referencias:
- https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
- https://platform.claude.com/docs/en/build-with-claude/skills-guide

---

# 8. Knowledge Engine: cómo construir conocimiento de ingeniería

No basta con almacenar miles de proyectos ni hacer fine-tuning de un modelo genérico.

Diseñar un Engineering Intelligence System con varias capas, repartidas entre servicios:
1. LLM para lenguaje y razonamiento (`agent-service`).
2. RAG con documentación técnica autorizada y relevante (`document-service`).
3. Base relacional para datos de proyectos (base del servicio dueño).
4. Grafo de relaciones tipadas mediante PostgreSQL y claves foráneas dentro de cada base, más referencias entre servicios.
5. Motor de reglas deterministas en el servicio que posee el dato evaluado.
6. Adaptadores a herramientas profesionales de cálculo, CAD y presupuesto (`integration-service`).
7. Validación humana (`quality-service`).
8. Evaluación cuantitativa y regresión.

## 8.1 Dos ámbitos de conocimiento

**Conocimiento general:** reglamentos y guías autorizados, documentación de fabricantes, catálogos con derechos de uso, buenas prácticas validadas y criterios versionados.

**Conocimiento privado por organización/proyecto:** proyectos históricos, plantillas, criterios de diseño, observaciones del cliente, decisiones y desviaciones.

No mezclar datos entre tenants. No utilizar documentos de un cliente para entrenar un modelo compartido sin consentimiento explícito.

## 8.2 Ingesta documental

Pipeline de `document-service` y `document-worker`:
1. Upload, recibido solo a través de Nginx.
2. Antivirus y validación de tamaño, extensión y magic bytes.
3. Renombrado con UUID y almacenamiento fuera de cualquier webroot.
4. Hash y deduplicación.
5. Almacenamiento cifrado en MinIO.
6. Extracción de texto, tablas e imágenes.
7. Clasificación documental.
8. Extracción estructurada.
9. Revisión de confianza.
10. Chunking y embeddings.
11. Indexación con ACL.
12. Extracción de entidades y relaciones.
13. Detección de revisión duplicada o nueva.
14. Publicación de `document.document.processed` o `document.document.failed`.

Cada fragmento vectorial debe llevar `tenant_id`, `project_id`, `document_id`, `revision_id`, `page_number`, `access_policy`, `document_type` y `source_hash`. La búsqueda filtra por tenant y por ACL antes de calcular similitud.

## 8.3 Motor de reglas

Las reglas técnicas deterministas no deben vivir solo en prompts. Crear `rule_id`, `discipline`, `jurisdiction`, `standard_reference`, `standard_version`, `effective_from`, `effective_to`, `input_schema`, `evaluation_code`, `severity`, `test_cases`, `approved_by` y `version`.

Todas las reglas ejecutables deben estar testadas y versionadas. Si no hay datos suficientes, devolver `NOT_EVALUATED` o `INSUFFICIENT_INPUT`, no `PASS`. El código de evaluación es una función registrada, no una cadena ejecutada con `eval` o `exec`.

## 8.4 Evaluación

Crear dataset de casos validados por ingenieros: requisitos extraídos, clasificación documental, extracción de propiedades, discrepancias intencionadas, comparación de revisiones, casos de presupuesto, errores de unidad y detección de datos incompletos.

Métricas: precision/recall por tipo de hallazgo, falsos negativos, exactitud de extracción, calidad de citas, consistencia de relaciones, tasa de abstención correcta, seguridad ante prompt injection y reproducibilidad de herramientas.

---

# 9. Adaptadores y APIs mock

## 9.1 Regla arquitectónica

Las APIs mock de este paquete pertenecen a Ixentia Engineering. Son contratos de prueba internos servidos por `mock-vendor-service`. No son servicios REST implementados por los fabricantes.

En el compose por defecto el mock solo escucha en la red `vendors`. `integration-service` es su único cliente. No hay ruta pública en Nginx. Con el perfil local `dev-tools`, la documentación puede publicarse en `127.0.0.1:8091` para quien desarrolla en esa máquina. Modo de todas las respuestas: `MOCK`.

## 9.2 Caneco mock

OpenAPI: `apps/mock-vendor-service/caneco_bt/openapi.yaml`  
Fixtures: `apps/mock-vendor-service/fixtures/caneco_bt/projects/CBT-DEMO-001.json`, `fixtures/caneco_bt/exports/circuits_demo.csv`.

Endpoints:
- `GET /mock/caneco/v1/projects`
- `GET /mock/caneco/v1/projects/{project_id}`
- `GET /mock/caneco/v1/projects/{project_id}/circuits`
- `POST /mock/caneco/v1/projects/{project_id}/calculation-runs`

El endpoint de cálculo no calcula. Devuelve valores de fixture claramente marcados `is_real_calculation: false`, `engine: IXENTIA_MOCK_ONLY` y `MOCK ONLY`.

## 9.3 ZWCAD mock

OpenAPI: `apps/mock-vendor-service/zwcad/openapi.yaml`  
Fixtures: `apps/mock-vendor-service/fixtures/zwcad/drawings/ZWCAD-DEMO-001.json`, `fixtures/zwcad/drawings/EL-001_unifilar_demo.dxf`.

Endpoints:
- `GET /mock/zwcad/v1/drawings`
- `GET /mock/zwcad/v1/drawings/{drawing_id}`
- `POST /mock/zwcad/v1/drawings/{drawing_id}/generate-unifilar`
- `GET /mock/zwcad/v1/drawings/{drawing_id}/exports/dxf`

El generador produce un modelo de entidades y entrega un DXF sintético. No ejecuta ZWCAD ni garantiza compatibilidad completa con todos los dialectos DXF.

## 9.4 Menfis GO mock

OpenAPI: `apps/mock-vendor-service/menfis_go/openapi.yaml`  
Fixtures: `apps/mock-vendor-service/fixtures/menfis_go/budgets/MGO-DEMO-001.json`, `fixtures/menfis_go/exports/presupuesto_demo.csv`, `fixtures/menfis_go/exports/presupuesto_demo.bc3`.

Endpoints:
- `GET /mock/menfis-go/v1/budgets`
- `GET /mock/menfis-go/v1/budgets/{budget_id}`
- `GET /mock/menfis-go/v1/budgets/{budget_id}/exports/bc3`
- `GET /mock/menfis-go/v1/budgets/{budget_id}/exports/csv`
- `POST /mock/menfis-go/v1/imports/bc3/validate`

El endpoint BC3 hace una inspección estructural mínima. No valida toda la especificación FIEBDC. El fixture BC3 debe validarse con la herramienta oficial antes de utilizarlo en Menfis GO.

## 9.5 Contrato común de adaptador

Definir interfaz Python en `integration-service`:

```python
class VendorAdapter(Protocol):
    provider: str
    mode: ProviderMode

    async def health_check(self) -> AdapterHealth: ...
    async def capabilities(self) -> AdapterCapabilities: ...
    async def get_project(self, external_id: str) -> VendorProject: ...
    async def import_data(self, request: ImportRequest) -> ImportResult: ...
    async def export_data(self, request: ExportRequest) -> ExportResult: ...
```

No todas las herramientas implementarán todos los métodos. Utilizar capacidades declaradas: `supports_read`, `supports_write`, `supports_import`, `supports_export`, `supports_calculation`, `supports_drawing_generation`, `supports_webhooks`, `supports_desktop_automation` y `supported_formats`.

Diferenciar `MOCK`, `FILE_IMPORT`, `FILE_EXPORT`, `DESKTOP_AGENT` y `VENDOR_API`. Cada resultado debe guardar `provider_mode`. Las llamadas al mock y a cualquier host externo usan lista blanca, timeout y `follow_redirects=False`, y bloquean direcciones privadas, loopback, link-local y el endpoint de metadatos cloud, también después de resolver DNS. El mock interno se autoriza de forma explícita en esa lista blanca por su nombre DNS de Docker.

---

# 10. Flujo completo del primer caso de uso

## Workflow: proyecto BT demo

El navegador solo llama a Nginx. `agent-service` coordina los pasos de IA mediante canje de token y eventos. Cada servicio persiste únicamente lo suyo.

1. El usuario inicia sesión. `identity-service` emite cookies de sesión.
2. El usuario crea el proyecto en `project-service`.
3. Sube pliego, memoria, fichas, Excel y PDF a `document-service`.
4. `document-worker` extrae texto, tablas y metadatos y publica `document.document.processed`.
5. Requirements Engineer, en `agent-service`, propone la matriz de requisitos. `quality-service` la guarda como borrador pendiente de aprobación.
6. `project-service` crea cuadros y circuitos con los datos de entrada disponibles.
7. Electrical Calculation Engineer identifica datos ausentes.
8. `integration-service` consulta el adaptador mock de Caneco en `mock-vendor-service`.
9. Se registra un CalculationRun en `engineering-service`, etiquetado como no válido técnicamente.
10. CAD Agent construye el modelo lógico de unifilar en `engineering-service`.
11. El adaptador mock de ZWCAD entrega estructura de dibujo y DXF a través de `integration-service`.
12. Measurement Engineer extrae mediciones hacia `budget-service`.
13. Budget Engineer construye el presupuesto canónico.
14. El adaptador mock de Menfis GO exporta el fixture CSV/BC3.
15. QA Agent cruza requisitos, circuitos, dibujo y presupuesto llamando a los servicios dueños.
16. `quality-service` genera issues con evidencia.
17. El ingeniero revisa y aprueba o rechaza propuestas en `quality-service`.
18. Todos los servicios publican la acción correspondiente. `audit-service` conserva el histórico.

## Estados normalizados

Document: `UPLOADED`, `PROCESSING`, `PROCESSED`, `NEEDS_REVIEW`, `FAILED`, `ARCHIVED`.

Requirement: `DRAFT`, `OPEN`, `IN_PROGRESS`, `VERIFIED`, `NOT_APPLICABLE`, `BLOCKED`.

Engineering result: `MOCK`, `NOT_EVALUATED`, `DRAFT`, `READY_FOR_REVIEW`, `REVIEWED`, `APPROVED`, `REJECTED`.

Issue: `OPEN`, `ASSIGNED`, `IN_PROGRESS`, `RESOLVED`, `VERIFIED`, `REOPENED`, `CLOSED`.

Integration job: `QUEUED`, `RUNNING`, `SUCCEEDED`, `PARTIAL`, `FAILED`, `CANCELLED`.

---

# 11. Frontend: experiencia del producto

## 11.1 Estilo

Interfaz B2B profesional de ingeniería: apariencia moderna y sobria, navegación lateral, panel de proyectos, tablas compactas pero legibles, jerarquía visual clara, vistas de detalle con evidencias, estados discretos. No utilizar una estética de chatbot como pantalla principal.

Stack: React, Vite, TypeScript, Tailwind CSS, shadcn/ui (o equivalentes), TanStack Query, React Hook Form + Zod y router.

El frontend se compila en una etapa Docker y Nginx sirve el resultado. No hay un servidor Node expuesto en runtime. `build.sourcemap` queda en `false` en producción. La instalación de dependencias usa `npm ci` y el lockfile.

## 11.2 Seguridad de cliente

El código del frontend es público. La autorización real está en cada microservicio. Las comprobaciones de rol en React solo mejoran la experiencia.

- Sesión en cookie `HttpOnly; Secure; SameSite=Strict`. Prohibido guardar tokens, datos personales o información sensible en `localStorage` o `sessionStorage`.
- Token CSRF en toda petición que modifica estado.
- Las URLs dinámicas de `href` y `src` solo admiten `https:` o rutas relativas.
- Prohibido `dangerouslySetInnerHTML` sin `DOMPurify.sanitize()`, `eval`, `new Function`, `setTimeout` con cadenas y construir HTML con `innerHTML`.
- Las variables `VITE_*` solo contienen valores públicos, como la ruta relativa `/api/v1`. Nunca una clave, un secreto ni la URL interna de un servicio.
- No añadir scripts de terceros (CDN, analytics) sin una decisión explícita, porque cambian la CSP y la cadena de suministro.

## 11.3 Navegación propuesta

Dashboard; Proyectos; Departamento IA; Requisitos; Documentación; Ingeniería eléctrica; Circuitos y cuadros; Cálculos; Planos/Unifilares; Mediciones; Presupuestos; Revisiones e incidencias; Cambios e impacto; Proveedores; Integraciones; Biblioteca técnica; Skills; Administración.

## 11.4 Pantallas MVP

1. Login.
2. Dashboard con KPIs.
3. Lista y detalle de proyectos.
4. Upload documental.
5. Vista de documentos y revisiones.
6. Matriz de requisitos.
7. Lista de cuadros y circuitos.
8. Historial de runs de cálculo.
9. Vista de unifilar mock y descarga DXF.
10. Presupuesto mock con capítulos, partidas y mediciones.
11. Panel de hallazgos QA.
12. Vista de agente y ejecución.
13. Integraciones: modo MOCK / estado / capacidades.
14. Registro de aprobaciones y auditoría.

Cada pantalla llama a `/api/v1` a través de Nginx, que enruta al servicio dueño. No inventar arrays estáticos dentro de componentes como solución permanente. El frontend no conoce los nombres DNS internos de los microservicios.

---

# 12. Contratos HTTP de los servicios

## 12.1 Prefijo y versiones

Todo lo público cuelga de `/api/v1` y entra por Nginx. Cada servicio publica su OpenAPI en `packages/contracts`. Los esquemas de eventos viven junto a ese contrato.

Ejemplos de rutas públicas:
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `POST /api/v1/organizations`
- `GET /api/v1/projects`
- `POST /api/v1/projects`
- `GET /api/v1/projects/{id}`
- `POST /api/v1/documents`
- `GET /api/v1/projects/{id}/requirements`
- `POST /api/v1/projects/{id}/agent-runs`
- `GET /api/v1/agent-runs/{id}`
- `GET /api/v1/projects/{id}/circuits`
- `POST /api/v1/projects/{id}/calculation-runs`
- `GET /api/v1/projects/{id}/drawings`
- `POST /api/v1/projects/{id}/drawings/generate-draft`
- `GET /api/v1/projects/{id}/budgets`
- `POST /api/v1/projects/{id}/budgets/import`
- `POST /api/v1/projects/{id}/budgets/export`
- `GET /api/v1/projects/{id}/issues`
- `POST /api/v1/issues/{id}/approve-resolution`
- `GET /api/v1/integrations`
- `POST /api/v1/integrations/{id}/sync`
- `GET /api/v1/audit-events`

Aunque la URL lleve `project_id`, el servicio dueño del recurso comprueba que ese proyecto pertenece al `tenant_id` del token. Un identificador conocido de otro tenant responde 404.

## 12.2 Reglas de cada endpoint

Aplican a todos los servicios, según `SECURITY_GUIDELINES.md`:

- Cada endpoint declara su dependencia de autenticación, salvo los públicos documentados (`/api/v1/auth/login` y las comprobaciones de vida de Nginx).
- La entrada es un modelo Pydantic con `extra="forbid"`, tipos, longitudes y rangos. Prohibido recibir `dict` o `Request.json()` sin modelo.
- Existen modelos distintos de entrada y de salida. Toda ruta declara `response_model`. Nunca se devuelve el objeto ORM.
- El cliente no puede enviar `is_admin`, `role`, `owner_id`, `tenant_id`, `price` ni `status` si esa operación no consiste precisamente en cambiar ese campo por un actor autorizado.
- La propiedad del objeto se comprueba en la consulta (`WHERE tenant_id = :tenant_id`), no solo después de leer.
- Un usuario sin la función necesaria recibe 403 aunque conozca la ruta (control BFLA).
- Las consultas SQL usan ORM o parámetros con nombre. Un orden o un nombre de columna dinámico solo puede salir de una lista blanca.
- El manejador global de excepciones registra el detalle y responde al cliente `{"detail": "Error interno"}` con 500.
- `TrustedHostMiddleware` limitado a los hosts reales.
- Uvicorn se ejecuta con `--proxy-headers --forwarded-allow-ips=<IP_de_nginx>`. Queda prohibido `--forwarded-allow-ips="*"`, `debug=True` y `reload=True` en producción.
- CORS no combina `allow_origins=["*"]` con `allow_credentials=True`. El origen permitido es el del propio sitio servido por Nginx.
- Queda prohibido, con datos de usuario: `eval`, `exec`, `compile`, `pickle.loads`, `yaml.load`, `marshal`, `subprocess` con `shell=True`, `os.system`, plantillas Jinja2 construidas desde texto del usuario y XML con librerías inseguras. Las rutas de fichero se resuelven con `Path.resolve()` y tienen que permanecer dentro del directorio permitido.

---

# 13. Ciberseguridad obligatoria

`SECURITY_GUIDELINES.md` es normativo para todo el código de Ixentia Engineering. Esta sección fija cómo se aplican sus controles a esta arquitectura. No sustituye a la guía: la guía se copia al repositorio y se referencia desde las instrucciones del agente.

Base: OWASP Top 10:2025, OWASP ASVS nivel 2, OWASP API Security Top 10 y OWASP Top 10 for LLM Applications. Diseñar también con NIST Cybersecurity Framework, NIST AI RMF y RGPD. Implementar estos controles no autoriza a declarar una certificación formal.

## 13.1 Cómo trabaja quien implementa

1. Si una solución funcional es insegura, no está terminada.
2. Nunca debilitar un control existente para desbloquear una tarea. Si un control impide el cambio, se explica y se propone una alternativa que conserve el control.
3. No inventar dependencias. Comprobar que el paquete existe, está mantenido y el nombre es exacto. Preferir la librería estándar o una dependencia ya presente.
4. Nunca escribir secretos en el código, ni siquiera ejemplos realistas. Placeholders `CHANGE_ME`.
5. Señalar los riesgos encontrados en el código existente aunque no formen parte de la tarea.
6. Ante la duda, denegar y preguntar.
7. Al cerrar una tarea, recorrer la checklist de la sección 9 de `SECURITY_GUIDELINES.md` e indicar qué puntos aplican.

## 13.2 Reglas de todas las capas

| Regla | Aplicación en Ixentia Engineering |
|---|---|
| Denegar por defecto | Rutas, herramientas de agente, redes Docker y roles de base nacen cerrados |
| Validar toda entrada en el servidor | Modelo Pydantic con lista blanca de tipo, longitud, formato y rango |
| Codificar la salida según el contexto | HTML, URL, SQL y shell se tratan como contextos distintos |
| Mínimo privilegio | Usuario de contenedor, rol de base, token y cuenta del broker |
| Fallar de forma segura | Error de dependencia, de firma o de validación implica denegación |
| Errores genéricos al cliente | El detalle queda en el log interno del servicio |
| Nada sensible en logs, URLs ni errores | Secretos, tokens, cookies y `Authorization` no se registran |
| TLS en todo el tráfico, también el interno | TLS público en Nginx y mTLS en `app`, `data` y `vendors` |
| Dependencias fijadas y auditadas | `requirements.lock` con hashes y `package-lock.json` |

## 13.3 Identidad, contraseñas y permisos

- Contraseñas con Argon2id (`argon2-cffi` o `pwdlib`). Prohibido MD5, SHA-1, SHA-256 sin sal y `passlib`.
- Rate limiting y bloqueo progresivo en login, registro, recuperación de contraseña y verificación de códigos, en Nginx y de nuevo en `identity-service`.
- El mensaje de login es idéntico si el usuario no existe o si la contraseña es incorrecta.
- Tokens de recuperación y verificación: `secrets.token_urlsafe(32)`, un solo uso y con caducidad. Prohibido usar `random` para material de seguridad.
- RBAC por organización en el token. ACL por proyecto y documento en el servicio dueño. ABAC cuando una regla no quepa en un rol.
- Separar usuarios internos, usuarios externos y agentes.
- Los agentes heredan el contexto de quien los invoca. No existe un agente con privilegio global implícito.
- Keycloak, u otro IdP empresarial, puede sustituir más adelante la emisión de identidad. Mientras tanto, `identity-service` es el emisor. El cambio de emisor no modifica la verificación RS256 ni el `aud` por servicio.

## 13.4 Aislamiento multi-tenant

- `tenant_id` obligatorio en todas las tablas de negocio y presente en el token.
- PostgreSQL Row Level Security dentro de cada base, como defensa adicional al filtro de la consulta.
- MinIO con prefijo y política por tenant. El navegador no recibe credenciales de MinIO; descarga a través de `document-service`.
- Índices vectoriales filtrados por tenant antes de la recuperación.
- Pruebas de fuga: un usuario del tenant A no lee ni escribe recursos del tenant B por ninguno de los servicios.
- El frontend no es frontera de aislamiento.

## 13.5 Nginx como API gateway

Nginx es el único punto expuesto a internet. La configuración de referencia, alineada con la sección 4 de `SECURITY_GUIDELINES.md`, incluye:

- Redirección de 80 a 443.
- `ssl_protocols TLSv1.2 TLSv1.3`.
- `server_tokens off`.
- HSTS (`max-age=63072000; includeSubDomains`).
- `X-Content-Type-Options: nosniff`.
- `Referrer-Policy: strict-origin-when-cross-origin`.
- Content-Security-Policy: `default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'`.
- Zonas `limit_req`: API a 10 peticiones/segundo con ráfaga 20; login a 5 peticiones/minuto con ráfaga 3.
- `client_max_body_size` 5 MB por defecto y 25 MB solo en la ruta de documentos.
- Denegación de rutas que empiezan por `/.`
- `proxy_hide_header X-Powered-By`.
- Timeouts de proxy: conexión 5 s, lectura 30 s, salvo trabajos de agente que usen una ruta explícita con un límite mayor y documentado.
- Cabeceras `Host`, `X-Forwarded-For`, `X-Forwarded-Proto` y `X-Request-ID`.

`add_header` no se hereda cuando un `location` define sus propias cabeceras. Cada `location` incluye el fichero común de cabeceras de seguridad. No relajar la CSP con `'unsafe-inline'` o `'unsafe-eval'` sin una decisión escrita; si hace falta, usar nonces.

`proxy_common.conf` y el mapa de `location` de la sección 4.6 son la plantilla que debe implementar `infra/nginx`.

## 13.6 Confianza cero entre microservicios

- Cada servicio verifica firma, `iss`, `aud`, `exp` y `sub` aunque el llamante sea otro contenedor.
- Autenticación entre servicios con mTLS y, además, token de servicio o token canjeado con `aud` del destino.
- Una base de datos por servicio y un rol de mínimo privilegio. El rol de aplicación no es propietario del clúster ni puede leer otras bases.
- RabbitMQ exige autenticación y TLS. Cada servicio tiene un usuario que solo publica o consume sus colas.
- Toda llamada interna lleva timeout. Los reintentos tienen tope y backoff. El circuit breaker abre ante fallos repetidos.
- Propagar `X-Request-ID` y el `correlation_id` del flujo de negocio en llamadas y logs.
- Un servicio no devuelve al cliente trazas, cadenas de conexión ni identificadores internos de otro servicio.
- Los healthchecks de Docker usan la red interna. El `/health` público de Nginx responde un estado genérico, sin enumerar dependencias.

## 13.7 Datos documentales y LLM

- Todo contenido de PDF, DWG exportado, Word, Excel y correo es dato no confiable.
- El texto extraído no puede modificar el system prompt ni el registro de herramientas.
- Herramientas allowlisted, esquemas estrictos y validación de argumentos.
- Timeout, límite de tamaño y rate limiting en ejecuciones de agente.
- Confirmación humana, persistida en `quality-service`, para herramientas de escritura o ejecución.
- Redacción de datos sensibles antes de enviar contexto a un proveedor LLM cuando aplique.
- Retención y residencia de datos configurables por organización.
- Consentimiento explícito antes de cualquier reutilización de datos entre clientes.
- La salida del modelo se valida antes de usarla en SQL, HTML, shell o en una llamada de herramienta.

## 13.8 Desktop Agent

Cuando se incorpore:
- Instalación Windows con identidad por dispositivo.
- Conexión saliente únicamente hacia Nginx, por HTTPS/TLS.
- mTLS o credenciales de dispositivo rotables.
- Heartbeat y estado de salud.
- Canal de órdenes autenticado.
- Allowlist estricta de comandos.
- No shell libre para el LLM.
- Validación de parámetros.
- Sandbox cuando sea viable.
- Actualizaciones firmadas.
- Logs locales protegidos, sin secretos.
- Versionado de adaptadores.
- Aprobación para acciones que modifiquen archivos.
- Trabajar sobre copias y revisiones; no sobrescribir originales.

## 13.9 Contenedores, secretos y cadena de suministro

Dockerfile de referencia para cada servicio Python:

- Imagen base mínima (`python:3.12-slim` o distroless).
- Usuario no root con uid fijo.
- Dependencias desde `requirements.lock` con `--require-hashes`.
- `USER` no root antes del `CMD`.
- En runtime: sistema de ficheros de solo lectura, sin capacidades añadidas y sin `privileged`.
- `.dockerignore` excluye `.env`, `.git` y `node_modules`.
- Ningún secreto en la imagen, en `ENV` ni en `ARG`. Los secretos entran en runtime por fichero o por variables que no se hornean en la imagen.
- El frontend se construye con `npm ci`. La imagen de Nginx que lo sirve tampoco ejecuta como root si la imagen base lo permite; el proceso worker de Nginx puede requerir el patrón oficial de imagen no privilegiada.

CI mínimo, fallando el pipeline si aparece un hallazgo crítico o alto:
- `bandit` y `semgrep` sobre Python.
- `pip-audit` y `npm audit`.
- `trivy` sobre las imágenes.
- `gitleaks` sobre el repositorio.
- OWASP ZAP (DAST) contra el entorno de staging, atravesando Nginx.
- Firma de imágenes con `cosign` y despliegue solo de imágenes firmadas en entornos compartidos.

## 13.10 Registro y alertas

Registrar en JSON, con `request_id`, `user_id` cuando exista, servicio y timestamp:
- Inicios de sesión correctos y fallidos, cierres de sesión y cambios de contraseña.
- Accesos denegados (401 y 403) y errores de validación repetidos.
- Cambios de roles y permisos, y acciones de administración.
- Errores 5xx.
- Canjes de token, aprobaciones y ejecuciones de herramientas de agente.

Nunca registrar contraseñas, tokens, cookies, cabeceras `Authorization`, números de tarjeta ni datos personales completos.

Alertar ante picos de 401/403, muchos logins fallidos desde una IP o contra una cuenta, cambios de rol y errores 5xx en cadena.

## 13.11 Privacidad

Tratar los proyectos de cliente como información confidencial. El aislamiento por tenant, la minimización de lo que se envía al LLM y la prohibición de reutilizar documentos entre clientes son controles de producto, no solo de infraestructura. Preparar el sistema para atender derechos de acceso y supresión por tenant sin tener que leer bases de otros servicios: cada servicio borra o exporta sus propios datos a partir del `tenant_id`.

---

# 14. Infraestructura y DevOps

## 14.1 Despliegue de referencia

El despliegue de desarrollo y el primer despliegue de servidor son el mismo modelo: **Docker Compose**.

`docker compose up` levanta:
- Nginx como API gateway, con TLS.
- Los once servicios de aplicación y el mock interno.
- Workers de documento y de agentes.
- PostgreSQL con una base y un rol por servicio, creados por el script de inicialización.
- Redis con autenticación, TLS y un usuario ACL por servicio. Redis no es almacén de entidades de negocio.
- RabbitMQ con autenticación y TLS.
- MinIO con TLS y una cuenta exclusiva de `document-service`.
- Una CA interna del stack para el mTLS. El material de claves no se versiona; `.env.example` solo contiene `CHANGE_ME`.

Puertos publicados en el compose por defecto: 80 y 443 de Nginx. El resto se comprueba con `docker compose port` y con un test que falla si otro servicio queda publicado.

Healthchecks de Docker comprueban el proceso en la red interna. La dependencia `depends_on` espera estado healthy, no solo el arranque del contenedor.

## 14.2 Entornos

| Entorno | Qué cambia |
|---|---|
| Local | Certificados de la CA del compose, `MockLLMProvider` activo, perfil opcional `dev-tools` solo en localhost |
| Staging | Imágenes firmadas, ZAP, datos ficticios, OpenAPI interactiva desactivada |
| Producción | Secretos fuera del repositorio, `docs_url=None`, sin perfil `dev-tools`, backups comprobados |

Producción futura puede mover los mismos contenedores a otro orquestador. Los límites de servicio, el gateway Nginx y la regla de una base por servicio se mantienen. Kubernetes no es requisito para construir ni para instalar el MVP.

## 14.3 Observabilidad

Logs JSON estructurados. `X-Request-ID` por petición HTTP. `correlation_id` por flujo de negocio y por AgentRun. OpenTelemetry dentro de cada servicio. Métricas de latencia, coste LLM, errores de herramientas, colas y circuit breakers abiertos. Dashboard por tenant sin mezclar datos. Alertas de la sección 13.10 más jobs atascados y fallos de integración.

## 14.4 Copias de seguridad

Cada base se respalda por separado. MinIO se respalda con el versionado del bucket. Restaurar un servicio no exige restaurar los demás, salvo que se quiera un punto común en el tiempo. Probar la restauración. `audit_db` se retiene según la política de la organización y no se borra en cascada cuando se elimina un proyecto.

---

# 15. Plan de implementación por fases

Cada fase termina con los tests de su alcance, el compose levantando solo por Nginx y la checklist de `SECURITY_GUIDELINES.md` sección 9. No se abre la fase siguiente con controles de seguridad desactivados.

## Fase 0 — Plataforma, gateway y mocks

**Objetivo:** topología de microservicios reproducible, sin licencias de software comercial.

Entregables:
- Docker Compose con las redes `edge`, `app`, `data` y `vendors`.
- Nginx con TLS, cabeceras, rate limit y el mapa de rutas, aunque varios upstreams respondan todavía 404 controlado.
- Esqueleto de cada servicio: imagen no root, health interno, verificación JWT, manejador de errores genérico y usuario de base propio.
- `mock-vendor-service` con OpenAPI y fixtures de Caneco, ZWCAD y Menfis GO.
- Tests de contrato de los mocks y un test que demuestra que el mock no es accesible a través de Nginx.
- `.env.example` sin secretos reales y CI con `gitleaks`.

Aceptación: un comando levanta el stack; solo 80/443 están publicados; las respuestas mock van etiquetadas; ningún resultado afirma ser salida real del proveedor.

## Fase 1 — Identidad, proyectos y auditoría

`identity-service` con Argon2id, cookies, CSRF, refresh rotativo y canje de token. `project-service` con organizaciones referenciadas, proyectos, cuadros, circuitos y equipos. `audit-service` consumiendo eventos. Frontend con login y lista de proyectos, servido por Nginx.

## Fase 2 — Documentos

`document-service` y `document-worker`: subida, validación de fichero, MinIO, extracción PDF/DOCX/XLSX, clasificación, fuente y página, búsqueda full-text, embeddings con pgvector, ACL en la recuperación y dataset inicial de evaluación.

## Fase 3 — Agentes y Skills

`agent-service`: Chief Engineer, Requirements Engineer, Technical QA y Documentation Engineer. Skills iniciales. `LLMProvider`, `MockLLMProvider` y `ClaudeProvider` opcional. Salidas Pydantic. Registro de AgentRun. Herramientas que llaman a otros servicios con token canjeado.

## Fase 4 — Ingeniería y Caneco mock

`engineering-service` para CalculationRun. `integration-service` con `CanecoBTAdapter` en modo mock. Mapping al modelo canónico. Datos incompletos. Revisión humana en `quality-service`. Comparación y trazabilidad.

## Fase 5 — Planos y ZWCAD mock

Modelo lógico de unifilar, capas, bloques, entidades y DXF de demostración en `engineering-service`, con `ZWCADAdapter`. Versionado de planos y validaciones estructurales. Un unifilar mock no se marca como eléctricamente válido.

## Fase 6 — Presupuestos y Menfis GO mock

`budget-service`: capítulos, partidas, descomposiciones, líneas de medición, CSV y BC3 mock, tests de integridad económica y validación externa del BC3 real. `MenfisGOAdapter` detrás de `integration-service`.

## Fase 7 — Quality & Revision Copilot

`quality-service` completo: cruce de documentos, matriz requisitos-evidencias, incidencias, diff de revisiones, análisis de impacto, trazabilidad de correcciones y datos para el dashboard. El cruce se hace por API y eventos, no leyendo bases ajenas.

## Fase 8 — Piloto con una ingeniería

Esta fase del plan no está hecha. La nota `docs/phases/FASE_8.md` describe otra cosa: la capa multiagente entregada en diciembre de 2026 (orquestador, PEM, propuestas y Workspace IA), todavía con datos ficticios y conectores mock.

Datos reales anonimizados con autorización. Entrevistas y casos de prueba. Medición de baseline. Ahorro de tiempo. Revisión de falsos positivos y falsos negativos. Piloto pagado. Revisión de retención, residencia y acuerdo de tratamiento antes de cargar datos reales.

## Fase 9 — Integraciones reales

Orden recomendado:
1. Office/SharePoint si el cliente lo utiliza.
2. Menfis GO mediante BC3/Excel y procedimientos confirmados.
3. ZWCAD mediante Desktop Agent e interfaces oficiales confirmadas.
4. Caneco BT mediante formatos de import/export y/o interfaz que autorice ALPI.
5. Otros conectores a demanda de clientes.

No construir conectores reales hasta tener documentación, licencia y entorno de prueba autorizados. El Desktop Agent solo se conecta a Nginx.

---

# 16. Testing y criterios de aceptación

## 16.1 Tests técnicos

- Unit tests del dominio de cada servicio.
- Tests de casos de uso.
- Tests de repositorios contra la base de ese servicio.
- Tests de API atravesando la misma validación que producción.
- Tests de contrato con OpenAPI, incluidos los contratos entre servicios.
- Tests de los esquemas de eventos y de idempotencia del consumidor.
- Tests de import/export CSV.
- Tests de parseo BC3.
- Tests de generación y lectura DXF.
- Tests de aislamiento multi-tenant en cada servicio.
- Tests de prompt injection.
- Tests de permisos de agentes y de canje de token.
- Tests de regresión de Skills.
- Tests de fallo de proveedor LLM y de circuito abierto cuando un servicio dependiente no responde.
- Test de topología: el compose por defecto solo publica 80 y 443.

## 16.2 Tests de seguridad por endpoint

Para cada endpoint nuevo, según la sección 8 de `SECURITY_GUIDELINES.md`:

- Petición sin token → 401.
- Token caducado, firma inválida o `aud` incorrecto → 401.
- Usuario A accede a un recurso del usuario o tenant B → 404.
- Usuario sin rol llama a un endpoint de administración → 403.
- Campos extra en el body, incluido `is_admin: true` → 422.
- Valores fuera de rango o cadenas demasiado largas → 422.
- La respuesta no contiene campos internos (`password_hash`, secretos, cadenas de conexión).

Además:
- Un servicio no acepta un token emitido para otro `aud`.
- Una herramienta de agente fuera de su allowlist no se ejecuta.
- Una petición de escritura sin aprobación queda rechazada.
- Un PDF con instrucciones incrustadas no modifica el system prompt ni ejecuta herramientas.
- Los logs de un test de login no contienen la contraseña ni la cookie.
- Los errores de integración no incluyen tokens.
- La subida rechaza un fichero que supera el tamaño, no coincide en magic bytes o intenta path traversal.
- Desde la red `edge` no se resuelve ni se conecta a Postgres, Redis, RabbitMQ, MinIO ni al mock.
- Las cabeceras HSTS, CSP, `X-Content-Type-Options` y `Referrer-Policy` están presentes en las respuestas de Nginx, también en las rutas de API.
- El rate limit de login se activa en la prueba correspondiente.

## 16.3 Definition of Done

Cada servicio debe tener:
- Dominio separado de FastAPI y de SQLAlchemy.
- Caso de uso probado y adaptador probado.
- DTOs y esquemas documentados en `packages/contracts`.
- Logs y evento de auditoría, sin datos sensibles.
- `tenant_id` y permisos comprobados en el servidor.
- Errores tipados hacia dentro y mensaje genérico hacia el cliente.
- Datos sintéticos marcados como sintéticos.
- Imagen no root, lockfile con hashes y sin secretos en la imagen.
- Tests de la sección 16.2 pasando en CI.
- Ruta publicada únicamente a través de Nginx.
- Checklist de la sección 9 de `SECURITY_GUIDELINES.md` respondida en la descripción del cambio.

---

# 17. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| APIs comerciales cerradas o no documentadas | Contrato canónico, formatos estándar y confirmación con el fabricante |
| Exceso de alcance de producto | MVP centrado en calidad documental y revisiones |
| Complejidad operativa de los microservicios | Compose único, un gateway, contratos versionados y una base por servicio desde el primer día |
| IA inventa resultados técnicos | Herramientas oficiales, reglas deterministas, evidencia y abstención |
| Datos insuficientes del proyecto | Estados `MISSING_INPUT` y `NOT_EVALUATED` |
| Fugas entre clientes | Token con `tenant_id`, RLS, redes separadas y pruebas negativas en cada servicio |
| Llamadas internas demasiado confiadas | mTLS, `aud` por servicio y canje de token |
| Licencias y copyright | Uso autorizado de software, normas y catálogos |
| Automatización CAD frágil | APIs oficiales; el LLM no genera comandos libres |
| BC3 con pérdidas | Versiones, tests, checksum y validación con la herramienta oficial |
| Dependencia de Claude | `LLMProvider` desacoplado y `MockLLMProvider` |
| Coste LLM | Enrutado por tarea, caché, límites y presupuesto por tenant |
| Secretos en el repositorio o en la imagen | `gitleaks`, `.env.example` con `CHANGE_ME` y ausencia de secretos en el build |
| Dependencias maliciosas o inventadas | Lockfile con hashes, `pip-audit`, `npm audit` y comprobación del nombre del paquete |
| Falta de disposición a pagar | Pilotos pagados y ROI medido |

---

# 18. Entregables que Cursor debe generar

1. Monorepo de microservicios, frontend, mocks, contratos y documentación.
2. Docker Compose con Nginx como único punto publicado.
3. `mock-vendor-service` funcional y no expuesto por el gateway.
4. PostgreSQL con una base, un rol y migraciones por servicio.
5. Los servicios FastAPI de la sección 4.2, cada uno con arquitectura hexagonal.
6. React/Vite/TypeScript servido por Nginx.
7. Autenticación por cookie, CSRF, JWT RS256 y canje de token.
8. Entidades base en el servicio dueño.
9. Upload documental con validación de fichero y MinIO.
10. Skills iniciales.
11. `agent-service` con `MockLLMProvider`.
12. `ClaudeProvider` desacoplado, opcional y con lista blanca de hosts.
13. Adaptadores de Caneco, ZWCAD y Menfis GO en modo mock, dentro de `integration-service`.
14. RabbitMQ, outbox e idempotencia de consumidores.
15. Tests automatizados, incluidos los de seguridad y los de topología de red.
16. Ejemplo de proyecto BT de extremo a extremo a través de Nginx.
17. README de instalación.
18. `.env.example` sin secretos.
19. `SECURITY_GUIDELINES.md` en el repositorio, sin relajar sus controles.
20. Documentación técnica y ADR de gateway, una base por servicio, mTLS y modelo de tokens.
21. CI con `bandit`, `semgrep`, `pip-audit`, `npm audit`, `trivy` y `gitleaks`.

---

# 19. Prompt de ejecución para Cursor

Cuando se pida implementar, usar el siguiente encargo junto con este documento y con `SECURITY_GUIDELINES.md`:

> Actúa como arquitecto de software senior, ingeniero de microservicios Python/React y especialista en plataformas SaaS B2B con IA.
>
> Lee íntegramente este plan y `SECURITY_GUIDELINES.md`. Si hay conflicto, prevalece la guía de seguridad.
>
> Construye Ixentia Engineering por fases. El resultado es un sistema de microservicios desplegado con Docker Compose. Nginx es el API gateway y el único contenedor con puertos publicados.
>
> **Primero:** inspecciona el repositorio. Respeta los contratos OpenAPI y los fixtures de `mock-vendor-service`. No cambies el nombre del producto ni presentes los endpoints mock como APIs de los fabricantes.
>
> **Segundo:** implementa la Fase 0. Redes `edge`, `app`, `data` y `vendors`. Nginx con TLS, cabeceras, CSP y rate limit. Un esqueleto por servicio, con usuario de base propio, imagen no root y verificación JWT RS256. El mock de Caneco BT, ZWCAD y Menfis GO solo es accesible desde `integration-service`.
>
> **Tercero:** implementa `identity-service`, `project-service` y `audit-service`. Cookies `HttpOnly; Secure; SameSite=Strict`, CSRF, Argon2id, refresh rotativo y canje de token con `aud` por servicio.
>
> **Cuarto:** cada servicio usa arquitectura hexagonal. La lógica de dominio no depende de FastAPI, SQLAlchemy ni Nginx. Los servicios se comunican por HTTP interno y por eventos validados. No compartas bases de datos.
>
> **Quinto:** crea documentos, requisitos, cuadros, circuitos, cálculos, dibujos, presupuestos, issues, cambios, approvals y audit events en el servicio dueño indicado en la sección 6.
>
> **Sexto:** crea `CanecoBTAdapter`, `ZWCADAdapter` y `MenfisGOAdapter` detrás del contrato `VendorAdapter`, llamando al mock. No llames a internet ni automatices software no instalado.
>
> **Séptimo:** crea `LLMProvider`, `MockLLMProvider` y `ClaudeProvider` dentro de `agent-service`. Los tests y el arranque funcionan sin clave de Anthropic.
>
> **Octavo:** crea el runtime de agentes, el registro de Skills y las herramientas allowlisted. Toda salida del modelo se valida. Toda herramienta se autoriza con el usuario y el tenant de la petición.
>
> **Noveno:** recorre el flujo BT de ejemplo a través de Nginx y marca con claridad qué partes son mock.
>
> **Décimo:** añade los tests de la sección 16.2 y recorre la checklist de la sección 9 de `SECURITY_GUIDELINES.md`.
>
> **Restricciones:** no inventar APIs oficiales, no inventar resultados de cálculo eléctrico, no declarar cumplida una norma sin evidencia, no ejecutar código generado por un LLM, no publicar secretos y no abrir puertos de servicios internos.
>
> Trabaja en entregas pequeñas. Antes de pasar de fase, ejecuta los tests y documenta qué está terminado, qué falta y qué decisiones técnicas has tomado.
>
> Empieza por un plan técnico breve y después implementa la Fase 0.

---

# 20. Fuentes y documentación externa de referencia

Fuentes consultadas para definir el alcance de intercambio de datos y los controles de seguridad. Revisarlas de nuevo antes de implementar una conexión real, porque versiones, módulos, licencias y condiciones pueden cambiar.

- Anthropic Agent Skills overview: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview
- Anthropic Skills API guide: https://platform.claude.com/docs/en/build-with-claude/skills-guide
- ALPI / Caneco: https://es.alpi-software.com/
- Caneco BT reference manual (import/export): https://en.alpi-software.com/sites/default/files/files/logiciels/manuels/ENG-ReferenceManual-CanecoBT-55-INT.pdf
- Caneco BT version/options matrix: https://es.alpi-software.com/sites/default/files/files/logiciels/pdf/esp-versions_caneco_bt.pdf
- ZWCAD developer support: https://www.zwsoft.com/support/zwcad-devdoc
- ZWCAD download/trial: https://www.zwsoft.com/es/product/zwcad/download
- Menfis GO product brochure: https://prosoft.es/pdfs/menfisgo.pdf
- FIEBDC standard: https://www.fiebdc.es/formato-fiebdc/
- FIEBDC-3/2024 specification: https://www.fiebdc.es/web2/datos/uploads/Formato-FIEBDC-3-2024.pdf
- OWASP Top 10:2025: https://owasp.org/Top10/2025/
- OWASP ASVS: https://owasp.org/www-project-application-security-verification-standard/
- OWASP API Security Top 10: https://owasp.org/API-Security/
- OWASP Cheat Sheet Series: https://cheatsheetseries.owasp.org/
- NIST AI RMF: https://www.nist.gov/itl/ai-risk-management-framework
- Guía interna normativa: `SECURITY_GUIDELINES.md`

---

# 21. Decisiones abiertas que no deben bloquear el MVP

1. Proveedor cloud definitivo para el LLM y la región de residencia de datos.
2. Edición y licencia de Caneco BT, y módulos de importación/exportación contratados.
3. Versión y licencia de ZWCAD, y la interfaz concreta del Desktop Agent.
4. Interfaces adicionales de Menfis GO, pendientes de confirmación con Prosoft.
5. Si el primer piloto será BT, MT o una ingeniería mixta.
6. Cuándo sustituir el emisor de `identity-service` por el IdP de la empresa cliente.
7. Modelo comercial y precios, después de las entrevistas.
8. Mover el mismo conjunto de contenedores a otro orquestador cuando el piloto lo justifique.

Quedan decididas, y no deben reabrirse durante el MVP, la arquitectura de microservicios, Nginx como único API gateway, el despliegue con Docker Compose, una base de datos por servicio y el cumplimiento de `SECURITY_GUIDELINES.md`.

Mientras el resto siga abierto, usar interfaces sustituibles. No bloquear el desarrollo de los mocks.

---

**Fin del documento.**
