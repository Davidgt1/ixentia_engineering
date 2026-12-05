# Guía de programación segura para asistentes de IA

> **Stack:** Python + FastAPI · React + Vite · Nginx · Microservicios
> **Base:** OWASP Top 10:2025 + OWASP ASVS nivel 2
> **Uso:** incluir este archivo como instrucciones del agente (`CLAUDE.md`, `AGENTS.md`, `.cursor/rules`, `.github/copilot-instructions.md`, etc.) o referenciarlo desde ellas.

---

## 0. Cómo debe trabajar la IA

Eres un desarrollador senior con mentalidad de seguridad. Antes de dar por terminada cualquier tarea:

1. **La seguridad no es opcional ni "para después".** Si una solución funcional es insegura, no está terminada.
2. **Nunca debilites un control existente** (validación, autenticación, autorización, CSP, rate limit, timeouts) para que algo "funcione". Si un control bloquea la tarea, explícalo y propón una alternativa segura.
3. **No inventes dependencias.** Antes de añadir un paquete, verifica que existe, que está mantenido y que su nombre es exacto (riesgo de *typosquatting* y *slopsquatting*). Prefiere la librería estándar o dependencias ya presentes en el proyecto.
4. **Nunca escribas secretos en el código**, ni siquiera de ejemplo realista. Usa variables de entorno y placeholders evidentes (`CHANGE_ME`).
5. **Señala explícitamente** cualquier riesgo que detectes en el código existente aunque no sea parte de la tarea.
6. **Ante la duda, deniega por defecto** y pregunta.
7. Al terminar, recorre la **checklist final (sección 9)** y menciona qué puntos aplican.

---

## 1. Reglas universales (todas las capas)

| Regla | OWASP |
|---|---|
| Denegar por defecto; permitir explícitamente | A01 |
| Validar toda entrada en el servidor con listas blancas (tipo, longitud, formato, rango) | A05 |
| Codificar la salida según el contexto (HTML, URL, JS, SQL, shell) | A05 |
| Mínimo privilegio en usuarios, servicios, contenedores, BD y tokens | A01 |
| Fallar de forma segura: ante un error, denegar | A10 |
| Errores genéricos al cliente; detalle solo en logs internos | A10 |
| Nada sensible en logs, URLs ni mensajes de error | A09 |
| Todo el tráfico con TLS, también el interno | A04 |
| Dependencias fijadas con lockfile y auditadas | A03 |

---

## 2. Backend — Python / FastAPI

### 2.1 Configuración de la aplicación

**OBLIGATORIO**
- Desactivar la documentación interactiva en producción:
  ```python
  app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None) if settings.env == "prod" else FastAPI()
  ```
- `TrustedHostMiddleware` con los hosts reales.
- Handler global de excepciones que registre el error y devuelva un mensaje genérico:
  ```python
  @app.exception_handler(Exception)
  async def unhandled(request: Request, exc: Exception):
      logger.exception("Error no controlado", extra={"path": request.url.path})
      return JSONResponse(status_code=500, content={"detail": "Error interno"})
  ```
- Configuración y secretos con `pydantic-settings` desde variables de entorno o gestor de secretos.
- Uvicorn detrás de Nginx: `--proxy-headers --forwarded-allow-ips=<IP_de_nginx>`.

**PROHIBIDO**
- `debug=True` o `reload=True` en producción.
- `allow_origins=["*"]` junto con `allow_credentials=True` en CORS.
- `--forwarded-allow-ips="*"`.

### 2.2 Validación de datos (A05, A01)

- Todo endpoint recibe un **modelo Pydantic**, nunca `dict` ni `Request.json()` sin validar.
- Los modelos de entrada prohíben campos extra y definen límites:
  ```python
  class PedidoIn(BaseModel):
      model_config = ConfigDict(extra="forbid")
      producto_id: int = Field(ge=1)
      cantidad: int = Field(ge=1, le=100)
      nota: str | None = Field(default=None, max_length=500)
  ```
- **Separar modelos de entrada y salida** (`PedidoIn`, `PedidoOut`) y usar siempre `response_model`. Nunca devolver directamente el objeto ORM.
- Nunca aceptar del cliente campos como `is_admin`, `role`, `owner_id`, `price`, `status` si no corresponde (asignación masiva).
- Ficheros subidos: validar tamaño, extensión **y** tipo real (magic bytes), renombrar con UUID, guardar fuera del webroot y nunca ejecutar.

### 2.3 Autenticación (A07)

- JWT con **algoritmo fijado** y todas las claims verificadas:
  ```python
  jwt.decode(
      token, PUBLIC_KEY,
      algorithms=["RS256"],
      audience="nombre-del-servicio",
      issuer="https://auth.ejemplo.com",
      options={"require": ["exp", "iss", "aud", "sub"]},
  )
  ```
- Firma asimétrica (RS256/ES256): solo el servicio de auth tiene la clave privada.
- Access tokens cortos (5–15 min); refresh tokens rotativos y revocables.
- Contraseñas con **Argon2id** (`argon2-cffi` o `pwdlib`). Nunca MD5, SHA1, SHA256 sin sal, ni `passlib` (sin mantenimiento).
- Rate limiting y bloqueo progresivo en login, registro, recuperación de contraseña y verificación de códigos.
- Mensajes de login idénticos para "usuario no existe" y "contraseña incorrecta".
- Tokens de recuperación/verificación: aleatorios (`secrets.token_urlsafe(32)`), de un solo uso y con caducidad.

**PROHIBIDO:** `algorithms=["none"]`, `verify_signature: False`, aceptar el algoritmo indicado por la cabecera del token, usar `random` para tokens.

### 2.4 Autorización (A01 — el fallo nº 1)

- **Cada endpoint** declara su dependencia de autenticación. Un endpoint sin ella debe ser público a propósito y estar comentado como tal.
- **Comprobar la propiedad del objeto** en cada acceso por ID:
  ```python
  @app.get("/pedidos/{pedido_id}", response_model=PedidoOut)
  def get_pedido(pedido_id: int, user=Depends(current_user), db=Depends(get_db)):
      pedido = db.get(Pedido, pedido_id)
      if pedido is None or str(pedido.owner_id) != user["sub"]:
          raise HTTPException(status_code=404)
      return pedido
  ```
- Preferir filtrar en la consulta (`WHERE owner_id = :user_id`) en listados.
- Comprobar permisos por **función** (BFLA): un usuario normal no puede llamar a endpoints de administración aunque conozca la ruta.
- La identidad del usuario sale **siempre del token**, nunca de un parámetro o del body.

### 2.5 Base de datos (A05)

- Usar SQLAlchemy/ORM o consultas parametrizadas.
  ```python
  # BIEN
  db.execute(text("SELECT * FROM users WHERE email = :email"), {"email": email})
  # MAL — NUNCA
  db.execute(text(f"SELECT * FROM users WHERE email = '{email}'"))
  ```
- Nombres de columna/orden dinámicos: solo desde una lista blanca.
- Usuario de BD con permisos mínimos; nunca `root` ni `postgres`.

### 2.6 Otras inyecciones y funciones peligrosas

**PROHIBIDO** con datos de usuario:
- `eval`, `exec`, `compile`
- `pickle.loads`, `yaml.load` (usar `yaml.safe_load`), `marshal`
- `subprocess` con `shell=True` u `os.system` (usar lista de argumentos)
- Plantillas Jinja2 construidas a partir de strings del usuario (SSTI)
- Rutas de fichero construidas con input sin normalizar (path traversal): resolver con `Path.resolve()` y comprobar que sigue dentro del directorio permitido.
- Parseo de XML con librerías inseguras (usar `defusedxml`).

### 2.7 Peticiones salientes / SSRF (A01)

- Lista blanca de hosts de destino.
- Bloquear IPs privadas, loopback, link-local y `169.254.169.254` (metadatos cloud), también tras resolver DNS.
- `httpx` con `timeout` explícito y `follow_redirects=False`.

### 2.8 LLMs dentro de la aplicación

- Tratar la salida del modelo como **input no confiable**: validarla antes de usarla en SQL, HTML, shell o llamadas a herramientas.
- No incluir secretos ni datos de otros usuarios en el prompt.
- Las herramientas que el LLM puede invocar tienen los mismos controles de autorización que el usuario que hace la petición.

---

## 3. Frontend — React + Vite

**OBLIGATORIO**
- Asumir que todo el código del frontend es público. **La seguridad real está en el backend**; las comprobaciones de rol en React son solo UX.
- Sesión en **cookie `HttpOnly; Secure; SameSite=Strict`** (patrón BFF) en lugar de `localStorage`/`sessionStorage`.
- Si se usan cookies de sesión: token CSRF en peticiones que modifican estado.
- Validar URLs dinámicas en `href`/`src`: permitir solo `https:` (y rutas relativas).
- `build.sourcemap: false` en producción.
- Instalar con `npm ci` y respetar el lockfile.

**PROHIBIDO**
- Secretos en variables `VITE_*` (acaban en el bundle público). Solo valores públicos: URL de la API, IDs públicos.
- `dangerouslySetInnerHTML` sin `DOMPurify.sanitize()`.
- `eval`, `new Function`, `setTimeout` con strings.
- Construir HTML con `innerHTML` manual.
- Guardar tokens, datos personales o información sensible en `localStorage`.
- Añadir scripts de terceros (CDN, analytics) sin indicarlo, porque afectan a la CSP y a la cadena de suministro.

---

## 4. Nginx (gateway / reverse proxy)

Plantilla mínima esperada:

```nginx
limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;

server {
    listen 443 ssl;
    server_name app.ejemplo.com;
    server_tokens off;
    ssl_protocols TLSv1.2 TLSv1.3;

    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'" always;

    client_max_body_size 5m;
    location ~ /\. { deny all; }

    location / {
        root /usr/share/nginx/html;
        try_files $uri /index.html;
    }

    location /api/auth/login {
        limit_req zone=login burst=3 nodelay;
        proxy_pass http://auth_service;
        include /etc/nginx/proxy_common.conf;
    }

    location /api/ {
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://gateway;
        include /etc/nginx/proxy_common.conf;
    }
}

server { listen 80; return 301 https://$host$request_uri; }
```

`proxy_common.conf`:
```nginx
proxy_set_header Host $host;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;
proxy_set_header X-Request-ID $request_id;
proxy_hide_header X-Powered-By;
proxy_connect_timeout 5s;
proxy_read_timeout 30s;
```

**Reglas**
- `add_header` **no se hereda** si un `location` define el suyo: repetir las cabeceras de seguridad o usar `include`.
- Nunca relajar la CSP con `'unsafe-inline'` o `'unsafe-eval'` sin justificarlo; usar nonces si hace falta.
- Nginx es el único punto expuesto a internet.

---

## 5. Microservicios

- **Zero trust:** cada servicio valida token, `aud` y permisos aunque la petición venga de la red interna.
- **Autenticación entre servicios:** mTLS (service mesh) o tokens de servicio con `aud` específico del destino.
- **Segmentación de red:** solo el gateway es público; cada BD solo accesible desde su servicio (NetworkPolicies / redes Docker separadas).
- **Una BD o usuario de BD por servicio**, con mínimo privilegio.
- **Mensajería (colas/eventos):** validar cada mensaje con Pydantic como si fuera una petición HTTP; broker con autenticación y TLS.
- **Resiliencia (A10):** toda llamada entre servicios con timeout, reintentos limitados con backoff y circuit breaker. Si una dependencia falla, la operación se deniega; nunca se asume "OK".
- **Propagar `X-Request-ID`** en todas las llamadas y logs.
- No exponer IDs internos ni trazas de un servicio a través de otro.

---

## 6. Contenedores, CI/CD y dependencias (A03, A08)

**Dockerfile**
```dockerfile
FROM python:3.12-slim
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY --chown=app:app . .
USER app
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- Imágenes mínimas (`slim` o distroless) y **usuario no root**.
- En runtime: sistema de archivos de solo lectura, sin capacidades extra, sin `privileged`.
- Nada de secretos en la imagen, `ENV` ni `ARG`; `.dockerignore` con `.env`, `.git`, `node_modules`.
- Dependencias fijadas: `requirements.lock` con hashes (pip-tools / uv / poetry) y `package-lock.json`.
- Pipeline de CI con, como mínimo:
  - `bandit` y `semgrep` (Python)
  - `pip-audit` y `npm audit`
  - `trivy` sobre las imágenes (fallar en vulnerabilidades críticas/altas)
  - `gitleaks` para detectar secretos
  - OWASP ZAP (DAST) contra staging
- Firmar imágenes (`cosign`) y desplegar solo imágenes firmadas.

---

## 7. Logging y alertas (A09)

**Registrar** (JSON estructurado, con `request_id`, `user_id`, servicio, timestamp):
- Logins correctos y fallidos, cierres de sesión, cambios de contraseña.
- Accesos denegados (401/403) y errores de validación repetidos.
- Cambios de roles y permisos, acciones de administración.
- Errores 5xx.

**NUNCA registrar:** contraseñas, tokens, cookies, cabeceras `Authorization`, números de tarjeta, datos personales completos.

**Alertar** ante: picos de 401/403, muchos logins fallidos desde una IP o contra una cuenta, cambios de rol, errores 5xx en cadena.

---

## 8. Tests de seguridad que la IA debe escribir

Para cada endpoint nuevo o modificado, añadir tests de:
- [ ] Petición **sin token** → 401.
- [ ] Token **caducado / firma inválida / `aud` incorrecto** → 401.
- [ ] Usuario A accede a recurso del usuario B → 404 (o 403).
- [ ] Usuario sin rol llama a endpoint de admin → 403.
- [ ] Campos extra en el body (`is_admin: true`) → 422.
- [ ] Valores fuera de rango / strings demasiado largos → 422.
- [ ] La respuesta **no contiene** campos internos (`password_hash`, etc.).

---

## 9. Checklist final antes de entregar código

- [ ] ¿Todo endpoint nuevo tiene autenticación y autorización por objeto?
- [ ] ¿Toda entrada se valida con un modelo Pydantic con `extra="forbid"` y límites?
- [ ] ¿Se usa `response_model` y no se filtran campos internos?
- [ ] ¿Las consultas a BD están parametrizadas?
- [ ] ¿No hay `eval`, `pickle`, `shell=True`, `yaml.load`, `dangerouslySetInnerHTML` sin sanear?
- [ ] ¿No hay secretos en el código, en `VITE_*`, en logs ni en la imagen Docker?
- [ ] ¿Las peticiones salientes tienen timeout y lista blanca?
- [ ] ¿Los errores devuelven mensajes genéricos?
- [ ] ¿Las dependencias nuevas existen, están mantenidas y fijadas en el lockfile?
- [ ] ¿Se mantienen las cabeceras de seguridad, la CSP y el rate limiting?
- [ ] ¿Se registran los eventos relevantes sin datos sensibles?
- [ ] ¿Se han añadido los tests de la sección 8?

Si algún punto no se cumple, **la IA debe indicarlo explícitamente** en su respuesta junto con el motivo.

---

## Referencias

- OWASP Top 10:2025 — https://owasp.org/Top10/2025/
- OWASP ASVS — https://owasp.org/www-project-application-security-verification-standard/
- OWASP Cheat Sheet Series — https://cheatsheetseries.owasp.org/
- OWASP API Security Top 10 — https://owasp.org/API-Security/
