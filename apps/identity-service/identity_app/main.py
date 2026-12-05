from contextlib import asynccontextmanager

from fastapi import FastAPI
from ixentia_sdk import create_service_app

from identity_app.application.service import bootstrap_admin
from identity_app.infrastructure.db import init_db, session_factory
from identity_app.presentation.routes import router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    async with session_factory()() as session:
        await bootstrap_admin(session)
    yield


app = create_service_app(
    service_name="identity-service",
    routers=[router],
    public_routes={("POST", "/api/v1/auth/login"), ("POST", "/api/v1/auth/refresh")},
)
app.router.lifespan_context = lifespan
