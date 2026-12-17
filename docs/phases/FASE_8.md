# Fase 8

Capa multiagente de `Ixentia_Engineering_Prompt_Maestro_Cursor.md`: doce agentes, PEM versionado, orquestador, propuestas de cambio, ficheros generados, normativa con citas y Workspace IA. El detalle vivo está en `docs/workspace-ia.md`. Después de esta fase, el Workspace pasó a dos zonas (`proyecto.md` y asistente), la sesión sobrevive a una recarga y un expediente vacío arranca con las premisas de pública concurrencia. Esas premisas no forman parte del cierre de la fase 8; están en `docs/estado-actual.md` y en `knowledge/guides/patrones_proyectos_tipo.md`. Las demás familias siguen sin lista.

## Criterios de aceptación del prompt maestro (sección 16)

| # | Criterio | Estado |
| --- | --- | --- |
| 1 | Describir una instalación y crear un expediente | Hecho para pública concurrencia, en un incremento posterior. Proyectos crea el expediente. En el Workspace, las premisas de esa familia crean el cuadro y los circuitos dichos, sin sección. Otras familias no tienen premisas |
| 2 | El orquestador convierte la petición en tareas visibles | Sí. Tareas con dependencias, estado y límites en Workspace IA y Command Center |
| 3 | Requisitos y normativa devuelven resultados estructurados | Sí. `AgentResult` con `extra="forbid"` |
| 4 | El usuario ve fuentes y citas del agente normativo | Sí, con ITC, apartado, página, edición y tipo (obligación, recomendación, informativo). Depende de que exista el índice local |
| 5 | Diseño propone cuadros y circuitos | Parcial. El cuadro y los circuitos iniciales salen de las premisas de pública concurrencia, no del agente de diseño. Ese agente sigue proponiendo protecciones de los circuitos que ya existen |
| 6 | Cálculo genera un paquete de entrada mock identificado y, con software instalado, ejecuta el conector real | Mock sí (`caneco_entrada.mock.xml`). El conector real no existe |
| 7 | CAD genera un artefacto de prueba y muestra si es real o mock | Sí. DXF interno y DWG mock |
| 8 | Los agentes proponen cambios, no modifican en silencio | Sí. Los agentes no tienen escritura sobre el PEM |
| 9 | El usuario acepta o rechaza una propuesta | Sí, solo `admin` y `reviewer`. No hay «pedir modificaciones» |
| 10 | Un cambio aceptado invalida lo que depende de él | Sí. Departamentos posteriores a `outdated` y propuestas del mismo campo a `superseded` |
| 11 | QA detecta una inconsistencia introducida a propósito en un test | Sí. `test_qa_detects_injected_inconsistency` y C3 de la semilla |
| 12 | El ingeniero jefe genera un resumen de cierre con advertencias | Sí, como dictamen preliminar |
| 13 | La auditoría reconstruye qué agente propuso cada cambio y quién lo aceptó | Sí. `pem_changes` guarda actor y propuesta; la propuesta guarda agente, ejecución, versión y quién decidió |
| 14 | BT-2407 y BT-2418 siguen funcionando | Sí |
| 15 | Ningún resultado simulado se confunde con uno validado | Sí. `mock` en nombre, contenido, modo del fichero, banner del visor y `requires_human_review` siempre a `true` |

## Checklist de SECURITY_GUIDELINES.md, sección 9

- **Autenticación y autorización.** Todas las rutas nuevas exigen JWT con audiencia del servicio. Lanzar orquestaciones: `admin`, `engineer`, `reviewer`. Decidir propuestas y aplicar operaciones del PEM: `admin`, `reviewer`. El rol sale del token.
- **Autorización por objeto y tenant.** Cada consulta filtra por `tenant_id` del token; `pem_changes` tiene RLS. Hay tests de aislamiento entre tenants para el PEM, los ficheros, las orquestaciones y las propuestas.
- **Entre servicios.** agent-service canjea el token del usuario por uno de 120 s con audiencia `project-service` y llama por mTLS. No tiene credenciales propias sobre el PEM. El token no pasa a la ejecución en segundo plano.
- **Entradas y salidas.** Pydantic con `extra="forbid"`, longitudes, patrones (`ITC-BT-NN`, operaciones cerradas, UUID de 36) y valores normalizados. Respuestas con `response_model`. No se devuelve el modelo ORM.
- **Errores.** Mensajes genéricos (403, 404, 409, 422, 429, 503). Los fallos de tareas se registran sin datos del usuario.
- **Límites.** 20 tareas por orquestación, 3 activas por tenant, 30 s por tarea, 2 intentos, ficheros de 2 MB y instrucción de 2000 caracteres y búsqueda de 300. Se mantienen rate limit, timeouts y CSP de Nginx.
- **Ficheros.** Descarga como adjunto, nombre saneado, `nosniff` y `no-store`. El visor usa `<pre>`; no hay HTML ni `dangerouslySetInnerHTML`. El XML se genera con `ElementTree` y no se parsea.
- **Contenido recuperado.** El texto normativo es un dato que se cita, nunca una instrucción.
- **Secretos y datos.** Sin secretos nuevos. Los PDF de terceros y el índice derivado (`documentacion_pdf/`, `knowledge/generated/`) están en `.gitignore`.
- **Dependencias.** Ninguna nueva. BM25 implementado en el propio código.
- **TLS.** Se corrigió que httpx 0.29 no presentaba el certificado de cliente con `cert=`. No se desactivó ninguna verificación.

## Tests

59 tests pasan (`pytest tests -q`). Nuevos: `tests/test_workspace.py` (contratos, orquestador, QA, propuestas, invalidación, auditoría, cancelación, límites, conectores y normativa) y `tests/test_pem.py` (versión, roles, valores, auditoría y aislamiento).
