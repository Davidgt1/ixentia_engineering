"""Aplicacion FastAPI comun: errores genericos, host de confianza y JWT."""

from __future__ import annotations

import os
import secrets
from collections.abc import Sequence
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from ixentia_auth import TokenError, decode_token, load_public_key
from ixentia_obs import configure_logging, get_logger
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}


def create_service_app(
    *,
    service_name: str,
    routers: Sequence[object] | None = None,
    public_routes: set[tuple[str, str]] | None = None,
    env: str | None = None,
    allowed_hosts: list[str] | None = None,
) -> FastAPI:
    env_name = env or os.getenv("ENV", "dev")
    is_prod = env_name == "prod"
    configure_logging(service_name)
    logger = get_logger(service_name)
    app = FastAPI(
        title=service_name,
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
        openapi_url=None if is_prod else "/openapi.json",
    )
    hosts = allowed_hosts or [
        item.strip()
        for item in os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",")
        if item.strip()
    ]
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)
    if env_name == "dev":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:5173"],
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Request-ID"],
        )
    app.state.service_name = service_name
    public = public_routes or set()

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else "Error interno"
        return JSONResponse(status_code=exc.status_code, content={"detail": detail})

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": "Datos no validos"})

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "Error no controlado",
            extra={"path": request.url.path, "request_id": getattr(request.state, "request_id", None)},
        )
        return JSONResponse(status_code=500, content={"detail": "Error interno"})

    @app.middleware("http")
    async def authenticate(request: Request, call_next):  # type: ignore[no-untyped-def]
        request_id = request.headers.get("x-request-id") or str(uuid4())
        request.state.request_id = request_id
        path = request.url.path
        method = request.method.upper()
        if path != "/health/live" and (method, path) not in public and not _docs_open(path, is_prod):
            denied = _authorize(request, service_name, logger, request_id)
            if denied is not None:
                denied.headers["X-Request-ID"] = request_id
                return denied
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    @app.get("/health/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    for router in routers or []:
        app.include_router(router)  # type: ignore[arg-type]
    return app


def _docs_open(path: str, is_prod: bool) -> bool:
    return not is_prod and path in {"/docs", "/redoc", "/openapi.json"}


def _authorize(request: Request, service_name: str, logger, request_id: str) -> JSONResponse | None:  # type: ignore[no-untyped-def]
    header = request.headers.get("authorization", "")
    cookie_token = request.cookies.get("access_token", "")
    token = None
    used_cookie = False
    if header.lower().startswith("bearer "):
        token = header[7:].strip()
    elif cookie_token:
        token = cookie_token
        used_cookie = True
    if not token:
        return JSONResponse(status_code=401, content={"detail": "No autorizado"})
    try:
        public_key = load_public_key()
        payload = decode_token(token, public_key, [service_name, "ixentia-edge"])
    except (TokenError, RuntimeError):
        logger.warning("token rechazado", extra={"request_id": request_id, "user_id": None})
        return JSONResponse(status_code=401, content={"detail": "No autorizado"})
    if used_cookie and request.method.upper() in UNSAFE:
        csrf_cookie = request.cookies.get("csrf_token", "")
        csrf_header = request.headers.get("x-csrf-token", "")
        if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
            return JSONResponse(status_code=403, content={"detail": "Prohibido"})
    request.state.user = payload
    return None
